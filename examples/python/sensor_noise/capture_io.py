"""Read explicitly described little-endian native RAW or integer NPY captures."""
from pathlib import Path
from hashlib import file_digest
import numpy as np

from .common import InputError, integer, number

MAX_CAPTURE_BYTES = 512 * 2**20

def required(obj: dict, key: str, path: str):
    """Read a record field with its complete diagnostic path."""
    if not isinstance(obj, dict):
        raise InputError("E_SHAPE",path)
    if key not in obj:
        raise InputError("E_REQUIRED",f"{path}.{key}")
    return obj[key]

def load_capture(path: Path, record: dict, white: int, dtype: str | None,
                 step: float) -> tuple[np.ndarray,dict]:
    """Validate metadata before loading code values without the row padding."""
    prefix="capture_record"
    if required(record,"schema",prefix)!="noise-capture-record/0.2":
        raise InputError("E_CAPTURE_FORMAT",prefix+".schema")
    fmt=required(record,"format",prefix)
    fp=prefix+".format"
    get=lambda key:required(fmt,key,fp)
    w=integer(get("width"),fp+".width",lo=1)
    h=integer(get("height"),fp+".height",lo=1)
    bits=integer(get("container_bits"),fp+".container_bits",lo=1,hi=64)
    adc=integer(get("adc_bits"),fp+".adc_bits",lo=1,hi=bits)
    if integer(get("white_level"),fp+".white_level",lo=1)!=white or white>=2**adc:
        raise InputError("E_CAPTURE_FORMAT",fp+".white_level")
    packing=get("packing")
    for key,value,wanted in [("packing",packing,"unpacked"),("endianness",get("endianness"),"little"),
                             ("alignment",get("alignment"),"lsb")]:
        if value!=wanted:
            raise InputError("E_CAPTURE_FORMAT",fp+"."+key)
    if number(get("adc_lsb_dn"),fp+".adc_lsb_dn")!=1 or step!=1:
        raise InputError("E_ADC_STEP_UNSUPPORTED",fp+".adc_lsb_dn")
    if fmt.get("requant_step_dn") is not None:
        raise InputError("E_CAPTURE_FORMAT",fp+".requant_step_dn")
    if bits not in (8,16,32,64) or (path.suffix.lower()==".raw" and bits!=16):
        raise InputError("E_CAPTURE_FORMAT",fp+".container_bits")
    dt=np.dtype(f"<u{bits//8}")
    if dtype is not None:
        try:
            declared=np.dtype(dtype)
            matches=declared==dt if path.suffix.lower()==".raw" else (
                declared.kind in "iu" and declared.itemsize==dt.itemsize and declared.byteorder!=">")
        except TypeError:
            matches=False
        if not matches:
            raise InputError("E_SHAPE","dtype")
    stride=integer(get("raw_stride_bytes"),fp+".raw_stride_bytes",lo=w*dt.itemsize)
    if stride%dt.itemsize:
        raise InputError("E_CAPTURE_FORMAT",fp+".raw_stride_bytes")
    frames=required(record,"frames",prefix)
    if not isinstance(frames,list) or len(frames)<2:
        raise InputError("E_SHAPE",prefix+".frames")
    if stride*h*len(frames)>MAX_CAPTURE_BYTES:
        raise InputError("E_CAPTURE_SIZE",fp+".width")
    entries=[]
    indices=set()
    prev_index=prev_timestamp=None
    for i,frame in enumerate(frames):
        pos=f"{prefix}.frames[{i}]"
        file=required(frame,"file",pos)
        if not isinstance(file,str) or not file or Path(file).name!=file:
            raise InputError("E_CAPTURE_FORMAT",pos+".file")
        idx=integer(required(frame,"frame_index",pos),pos+".frame_index")
        ts=required(frame,"timestamp_ns",pos)
        if type(ts) is not int or not 0<=ts<=2**63-1:
            raise InputError("E_CAPTURE_FORMAT",pos+".timestamp_ns")
        if idx in indices or (prev_index is not None and idx<=prev_index):
            raise InputError("E_CAPTURE_FORMAT",pos+".frame_index")
        if prev_timestamp is not None and ts<prev_timestamp:
            raise InputError("E_CAPTURE_FORMAT",pos+".timestamp_ns")
        indices.add(idx)
        prev_index,prev_timestamp=idx,ts
        if required(frame,"kind",pos)!="dark":
            raise InputError("E_CAPTURE_FORMAT",pos+".kind")
        number(required(frame,"exposure_s_effective",pos),pos+".exposure_s_effective",positive=True)
        for key in ("analog_gain_effective","digital_gain_effective","monitor_photodiode"):
            if frame.get(key) is not None:
                number(frame[key],pos+"."+key,positive=True)
        for key in ("sensor_temp_c","housing_temp_c"):
            if frame.get(key) is not None:
                number(frame[key],pos+"."+key)
        for key in ("cg_mode_effective","pair_id"):
            if key in frame and (not isinstance(frame[key],str) or not frame[key]):
                raise InputError("E_CAPTURE_FORMAT",pos+"."+key)
        digest=frame.get("sha256")
        if digest is not None and (not isinstance(digest,str) or len(digest)!=64 or
                                   any(c not in "0123456789abcdefABCDEF" for c in digest)):
            raise InputError("E_CAPTURE_FORMAT",pos+".sha256")
        entries.append((file,digest))
    names={f for f,_ in entries}
    if path.name!=entries[0][0] or (len(names)!=1 and len(names)!=len(entries)):
        raise InputError("E_CAPTURE_FORMAT",prefix+".frames")
    def read(file,count,digests):
        if file.suffix.lower() not in (".raw",".npy") or file.resolve().parent!=path.resolve().parent:
            raise InputError("E_CAPTURE_FORMAT",prefix+".frames.file")
        try:
            size=file.stat().st_size
            if size>MAX_CAPTURE_BYTES:
                raise InputError("E_CAPTURE_SIZE","dark_stack")
            if file.suffix.lower()==".raw" and size!=count*h*stride:
                raise InputError("E_CAPTURE_SIZE","dark_stack")
            if digests:
                with file.open("rb") as fd:
                    actual=file_digest(fd,"sha256").hexdigest()
                if any(v.lower()!=actual for v in digests):
                    raise InputError("E_CAPTURE_FORMAT",prefix+".frames.sha256")
            if file.suffix.lower()==".raw":
                mm=np.memmap(file,mode="r",dtype=dt,shape=(count,h,stride//dt.itemsize))
                return mm[:,:,:w]
            a=np.load(file,mmap_mode="r",allow_pickle=False)
            if file.stat().st_size!=a.offset+a.nbytes:
                raise InputError("E_CAPTURE_SIZE","dark_stack")
            if count==1 and a.shape==(h,w):
                a=a[None]
            valid_dtype=(a.dtype.kind in "iu" and a.dtype.itemsize==dt.itemsize and a.dtype.byteorder!=">"
                         and (dtype is None or a.dtype==np.dtype(dtype)))
            if a.shape!=(count,h,w) or not valid_dtype or stride!=w*dt.itemsize:
                raise InputError("E_SHAPE","dtype" if not valid_dtype else "dark_stack")
            return a
        except InputError:
            raise
        except (OSError,ValueError,EOFError):
            raise InputError("E_SHAPE","dark_stack") from None
    if len(names)==1:
        array=read(path,len(entries),[d for _,d in entries if d])
    else:
        array=np.concatenate([read(path.parent/name,1,[digest] if digest else [])
                              for name,digest in entries],axis=0)
    return array,fmt
