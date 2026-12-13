using System;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;

namespace LadSD {
    internal static class TextUI {
        public static string Language="ru";
        public static string T(string r,string e,string z){return Language=="en"?e:Language=="zh"?z:r;}
    }
    internal static class Image {
        internal const long Size = 5368709120L, PackedSize = 1094208996L;
        internal const string PackedHash = "4db9194826c1e778128ce8b1aa1c051756211786b6c59f6d001ad7d51bfe2cd7";
        internal const string RawHash = "683c6ca4fd52fda230d1d224493d3f4a13446a4e29c99724bfe286b62213710f";
        static void Check(byte[] digest, string expected) {
            if (!String.Equals(BitConverter.ToString(digest).Replace("-", ""), expected, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException(TextUI.T("Контрольная сумма не совпала.","Checksum mismatch.","校验和不匹配。"));
        }
        internal static void CheckPayload(Stream exe, Action<long> progress) {
            if (exe.Length < PackedSize) throw new InvalidDataException(TextUI.T("Образ отсутствует в установщике.","The installer is missing its image.","安装程序缺少镜像。"));
            exe.Position = exe.Length - PackedSize;
            HashBytes(exe, PackedSize, PackedHash, progress);
            exe.Position = exe.Length - PackedSize;
        }
        internal static void Write(Stream exe, Stream disk, Action<long> progress) {
            using (var input = new GZipStream(exe, CompressionMode.Decompress, true))
            using (var sha = SHA256.Create()) {
                byte[] block = new byte[1024 * 1024];
                for (long pos = 0; pos < Size; pos += block.Length) {
                    Fill(input, block, block.Length);
                    sha.TransformBlock(block, 0, block.Length, block, 0);
                    disk.Write(block, 0, block.Length);
                    progress(pos + block.Length);
                }
                if (input.ReadByte() != -1) throw new InvalidDataException(TextUI.T("Неверная длина образа.","Incorrect image size.","镜像大小不正确。"));
                sha.TransformFinalBlock(block, 0, 0);
                Check(sha.Hash, RawHash);
            }
        }
        internal static void Verify(Stream disk, Action<long> progress) {
            disk.Position = 0;
            HashBytes(disk, Size, RawHash, progress);
        }
        static void HashBytes(Stream s, long count, string hash, Action<long> progress) {
            using (var sha = SHA256.Create()) {
                byte[] b = new byte[1024 * 1024];
                for (long done = 0; done < count;) {
                    int n = (int)Math.Min(b.Length, count - done);
                    Fill(s, b, n);
                    sha.TransformBlock(b, 0, n, b, 0);
                    done += n; progress(done);
                }
                sha.TransformFinalBlock(b, 0, 0);
                Check(sha.Hash, hash);
            }
        }
        static void Fill(Stream s, byte[] b, int n) {
            int at = 0;
            while (at < n) {
                int got = s.Read(b, at, n - at);
                if (got == 0) throw new EndOfStreamException(TextUI.T("Преждевременный конец данных.","Unexpected end of data.","数据意外中断。"));
                at += got;
            }
        }
    }
}
