import struct,json,os
src='loc_Quests任务表.locres'
raw=open(src,'rb').read()
p=33
p+=4
ln=struct.unpack_from('<i',raw,p)[0]; p+=4
p+=ln
cnt=struct.unpack_from('<I',raw,p)[0]; p+=4
entries=[]
for _ in range(cnt):
 p+=4
 kl=struct.unpack_from('<i',raw,p)[0]; p+=4
 key=raw[p:p+kl].rstrip(b'\0').decode('utf-8','replace'); p+=kl
 p+=4
 idx=struct.unpack_from('<I',raw,p)[0]; p+=4
 entries.append((key,idx))
n=struct.unpack_from('<i',raw,p)[0]; p+=4
arr=[]
for _ in range(n):
 l=struct.unpack_from('<i',raw,p)[0]; p+=4
 if l<0:
  s=raw[p:p+(-l)*2].decode('utf-16le','replace'); p+=(-l)*2
 elif l>0:
  s=raw[p:p+l].decode('latin1','replace'); p+=l
 else: s=''
 s=s.rstrip('\0')
 p+=4
 arr.append(s)
out={k:arr[i] for k,i in entries if 0<=i<len(arr)}
json.dump(out,open('loc_quests.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('loc_quests.json',len(out))
