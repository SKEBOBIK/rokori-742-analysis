using System.Security.Cryptography;
using System.Text;

// Reconstructed from FUN_14000a950. Resource offsets apply to build 742 only.
internal static class Rka2Reader
{
    const string ImageHash = "FCEBC798A5E1FEE2295D2C752E3440E4EA1B2A2D2C812ADA42FD43A1F2222031";
    const int ResourceOffset = 467024;
    const int ResourceSize = 61966686;
    static readonly UTF8Encoding Utf8 = new(false, true);

    static byte[] ReadBlock(BinaryReader input, int length)
    {
        var stream = input.BaseStream;
        if (length < 0 || length > stream.Length - stream.Position)
            throw new InvalidDataException("Record extends past the resource boundary.");
        var bytes = new byte[length];
        stream.ReadExactly(bytes);
        return bytes;
    }

    static List<string> Inventory(Stream resource)
    {
        using var input = new BinaryReader(resource, Utf8, leaveOpen: true);
        if (input.ReadUInt32() != 0x32414B52 || input.ReadUInt32() != 149)
            throw new InvalidDataException("Unexpected RKA2 header.");

        var rows = new List<string>();
        for (int i = 0; i < 149; i++)
        {
            string path = Utf8.GetString(ReadBlock(input, input.ReadUInt16()));
            ReadBlock(input, 64);
            string expected = Encoding.ASCII.GetString(ReadBlock(input, 64));
            int blocks = input.ReadByte();
            ReadBlock(input, blocks * 64);
            byte[] data = ReadBlock(input, input.ReadInt32());
            string digest = Convert.ToHexString(SHA256.HashData(data)).ToLowerInvariant();
            if (!digest.Equals(expected, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException($"Payload digest mismatch for {path}");
            rows.Add($"{path}\t{blocks}\t{data.Length}\t{digest}");
        }
        if (resource.Position != resource.Length)
            throw new InvalidDataException("Unexpected trailing data.");
        return rows;
    }

    static int Main(string[] args)
    {
        if (args.Length != 1)
        {
            Console.Error.WriteLine("Usage: Rokori742.Resources <path to RokoriPlayerBeta.exe>");
            return 2;
        }
        try
        {
            using var image = File.OpenRead(args[0]);
            if (Convert.ToHexString(SHA256.HashData(image)) != ImageHash)
                throw new InvalidDataException("Expected the reference build 742.");
            image.Position = ResourceOffset;
            var bytes = new byte[ResourceSize];
            image.ReadExactly(bytes);
            using var resource = new MemoryStream(bytes, writable: false);
            var rows = Inventory(resource);
            foreach (string row in rows)
                Console.WriteLine(row);
            return 0;
        }
        catch (Exception error) when (error is IOException or InvalidDataException
            or UnauthorizedAccessException or ArgumentException)
        {
            Console.Error.WriteLine(error.Message);
            return 1;
        }
    }
}
