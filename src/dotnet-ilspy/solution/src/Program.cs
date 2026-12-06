// BenchScope Pro: the made-up desktop app for this demo. This is the source
// the students are meant to recover; it ships only in solution/.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;

namespace BenchScope
{
    internal static class Program
    {
        private static int Main(string[] args)
        {
            Console.WriteLine($"BenchScope Pro {AppInfo.Version}  (c) 2025 BenchLab Instruments");
            if (args.Length == 0 || args[0] == "--help")
            {
                Console.WriteLine("Usage:");
                Console.WriteLine("  BenchScope --status");
                Console.WriteLine("  BenchScope --activate \"<name>\" <license key>");
                Console.WriteLine("  BenchScope --cloud-status \"<name>\" <license key>");
                return 0;
            }
            switch (args[0])
            {
                case "--status":
                    Console.WriteLine("License: not activated (demo mode, 2 channels, 10 kS/s)");
                    return 0;
                case "--activate" when args.Length == 3:
                    return Licensing.Activate(args[1], args[2]) ? 0 : 1;
                case "--cloud-status" when args.Length == 3:
                    if (!Licensing.Check(args[1], args[2]))
                    {
                        Console.WriteLine("Cloud sync needs a valid license.");
                        return 1;
                    }
                    var cfg = CloudConfig.Load();
                    Console.WriteLine($"Cloud sync: enabled, every {cfg.Interval} min (endpoint configured)");
                    return 0;
                case "--service" when args.Length == 2:
                    return ServiceMenu.Enter(args[1]) ? 0 : 1;
                default:
                    Console.WriteLine("Unknown option. Try --help.");
                    return 2;
            }
        }
    }

    internal static class AppInfo
    {
        public static string Version =>
            typeof(AppInfo).Assembly.GetName().Version?.ToString(3) ?? "0.0.0";
    }

    internal static class Licensing
    {
        // License keys look like BSP-1A2B-3C4D-5E6F.
        private const string Prefix = "BSP";
        private const string Salt = "BenchScope|";
        private const uint Mask = 0x1F2E;

        public static bool Activate(string name, string key)
        {
            if (Check(name, key))
            {
                Console.WriteLine($"Activated for {Normalize(name)}. Thank you!");
                return true;
            }
            Console.WriteLine("Invalid license key.");
            return false;
        }

        public static bool Check(string name, string key)
        {
            return string.Equals(MakeKey(name), key.Trim().ToUpperInvariant(), StringComparison.Ordinal);
        }

        internal static string Normalize(string name) =>
            new string(name.Trim().ToUpperInvariant().Where(c => !char.IsWhiteSpace(c)).ToArray());

        internal static string MakeKey(string name)
        {
            uint h = Fnv1a(Salt + Normalize(name));
            string a = ((h >> 16) & 0xFFFF).ToString("X4");
            string b = ((h & 0xFFFF) ^ Mask).ToString("X4");
            int sum = 0;
            foreach (char c in a + b)
                sum = (sum * 31 + c) & 0xFFFF;
            string c4 = sum.ToString("X4");
            return $"{Prefix}-{a}-{b}-{c4}";
        }

        private static uint Fnv1a(string s)
        {
            uint h = 2166136261;
            foreach (byte x in Encoding.UTF8.GetBytes(s))
            {
                h ^= x;
                h *= 16777619;
            }
            return h;
        }
    }

    internal sealed class CloudConfig
    {
        public string Endpoint { get; private set; } = "";
        public string ApiKey { get; private set; } = "";
        public int Interval { get; private set; }

        public static CloudConfig Load()
        {
            using var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("BenchScope.Resources.cloud.bin")
                               ?? throw new InvalidOperationException("missing resource");
            var data = new byte[stream.Length];
            stream.ReadExactly(data);
            byte[] key = SHA256.HashData(Encoding.UTF8.GetBytes("BenchScope-" + AppInfo.Version))[..16];
            using var aes = Aes.Create();
            aes.Key = key;
            byte[] plain = aes.DecryptCbc(data[16..], data[..16]);
            var text = Encoding.UTF8.GetString(plain);
            var cfg = new CloudConfig();
            foreach (var line in text.Split('\n', StringSplitOptions.RemoveEmptyEntries))
            {
                var kv = line.Split('=', 2);
                switch (kv[0].Trim())
                {
                    case "endpoint": cfg.Endpoint = kv[1].Trim(); break;
                    case "api_key": cfg.ApiKey = kv[1].Trim(); break;
                    case "interval_min": cfg.Interval = int.Parse(kv[1]); break;
                }
            }
            return cfg;
        }
    }

    internal static class ServiceMenu
    {
        // Not in --help. Field service only.
        private static readonly byte[] Secret = { 0x39, 0x3B, 0x36, 0x6B, 0x38, 0x28, 0x3B, 0x2E, 0x3F, 0x77, 0x15, 0x14, 0x16, 0x03 };

        public static bool Enter(string password)
        {
            string expected = new string(Secret.Select(b => (char)(b ^ 0x5A)).ToArray());
            if (password != expected)
            {
                Console.WriteLine("Access denied.");
                return false;
            }
            Console.WriteLine("SERVICE MODE: calibration tables unlocked, all channel limits off.");
            return true;
        }
    }
}
