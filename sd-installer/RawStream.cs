using System;
using System.ComponentModel;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace LadSD {
    // Physical devices require aligned addresses as well as sector-sized transfers.
    internal sealed class RawStream : Stream {
        const int Block=1024*1024;
        readonly SafeFileHandle handle;
        readonly long size;
        long cursor;
        IntPtr buffer;
        [DllImport("kernel32.dll",SetLastError=true)] static extern IntPtr VirtualAlloc(IntPtr address,UIntPtr bytes,uint type,uint protection);
        [DllImport("kernel32.dll")] static extern bool VirtualFree(IntPtr address,UIntPtr bytes,uint type);
        [DllImport("kernel32.dll",SetLastError=true)] static extern bool WriteFile(SafeFileHandle h,IntPtr source,int bytes,out int done,IntPtr overlapped);
        [DllImport("kernel32.dll",SetLastError=true)] static extern bool ReadFile(SafeFileHandle h,IntPtr dest,int bytes,out int done,IntPtr overlapped);
        [DllImport("kernel32.dll",SetLastError=true)] static extern bool SetFilePointerEx(SafeFileHandle h,long distance,out long pos,uint origin);
        [DllImport("kernel32.dll",SetLastError=true)] static extern bool FlushFileBuffers(SafeFileHandle h);
        internal RawStream(SafeFileHandle h,long length) {
            handle=h;size=length;buffer=VirtualAlloc(IntPtr.Zero,(UIntPtr)Block,0x3000,4);
            if(buffer==IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
        }
        public override bool CanRead{get{return true;}}
        public override bool CanWrite{get{return true;}}
        public override bool CanSeek{get{return true;}}
        public override long Length{get{return size;}}
        public override long Position{get{return cursor;} set{Seek(value,SeekOrigin.Begin);}}
        public override long Seek(long distance,SeekOrigin origin) {
            if(!SetFilePointerEx(handle,distance,out cursor,(uint)origin))throw new Win32Exception(Marshal.GetLastWin32Error());
            return cursor;
        }
        void Bounds(int n) {
            if(n<0 || n>Block || (n%512)!=0 || cursor<0 || cursor%512!=0 || cursor>size-n)
                throw new IOException(TextUI.T("Недопустимые границы операции на носителе.","Operation outside drive bounds.","操作超出存储设备范围。"));
        }
        public override int Read(byte[] dst,int off,int count) {
            Bounds(count);int read;
            if(!ReadFile(handle,buffer,count,out read,IntPtr.Zero))throw new Win32Exception(Marshal.GetLastWin32Error());
            if(read!=count)throw new EndOfStreamException(TextUI.T("Неполное чтение носителя.","Incomplete read from drive.","未能完整读取存储设备。"));
            Marshal.Copy(buffer,dst,off,read);cursor+=read;return read;
        }
        public override void Write(byte[] src,int off,int count) {
            Bounds(count);int done;Marshal.Copy(src,off,buffer,count);
            if(!WriteFile(handle,buffer,count,out done,IntPtr.Zero))throw new Win32Exception(Marshal.GetLastWin32Error());
            if(done!=count)throw new IOException(TextUI.T("Неполная запись на носитель.","Incomplete write to drive.","未能完整写入存储设备。"));
            cursor+=done;
        }
        public override void Flush(){if(!FlushFileBuffers(handle))throw new Win32Exception(Marshal.GetLastWin32Error());}
        public override void SetLength(long value){throw new NotSupportedException();}
        protected override void Dispose(bool disposing){
            if(buffer!=IntPtr.Zero){VirtualFree(buffer,UIntPtr.Zero,0x8000);buffer=IntPtr.Zero;}
            base.Dispose(disposing);
        }
    }
}
