import ctypes as C
from ctypes.util import find_library
def entries(path,wanted=frozenset()):
 L=C.CDLL(find_library('archive'))
 def bind(n,r,*a): 
  f=getattr(L,n);f.restype=r;f.argtypes=a;return f
 p=C.c_void_p;i=C.c_int;z=C.c_size_t;c=C.c_char_p;h=bind('archive_read_new',p)()
 bind('archive_read_support_filter_all',i,p)(h);bind('archive_read_support_format_rar',i,p)(h)
 op=bind('archive_read_open_filename',i,p,c,z);nex=bind('archive_read_next_header',i,p,C.POINTER(p));name=bind('archive_entry_pathname',c,p);rd=bind('archive_read_data',C.c_ssize_t,p,p,z);err=bind('archive_error_string',c,p);free=bind('archive_read_free',i,p)
 try:
  if op(h,str(path).encode(),1048576)<0:raise ValueError(err(h))
  e=p();buf=C.create_string_buffer(1048576)
  while True:
   s=nex(h,C.byref(e))
   if s==1:break
   if s<0:raise ValueError(err(h))
   n=name(e).decode().replace(chr(92),'/').rsplit('/',1)[-1]
   if n not in wanted:yield n,None;continue
   a=[]
   while True:
    m=rd(h,buf,len(buf))
    if m<0:raise ValueError(err(h))
    if m==0:break
    a.append(buf.raw[:m])
   yield n,b''.join(a)
 finally:free(h)
