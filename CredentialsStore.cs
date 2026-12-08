using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace RjSiWindowsClient;

public sealed record Credentials(string Username, string Password, bool AutoLogin);

public sealed class CredentialsStore
{
    private readonly string _filePath;

    public CredentialsStore()
    {
        string directory = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "RjSi");
        Directory.CreateDirectory(directory);
        _filePath = Path.Combine(directory, "credentials.dat");
    }

    public Credentials? Load()
    {
        if (!File.Exists(_filePath))
        {
            return null;
        }

        try
        {
            byte[] encrypted = File.ReadAllBytes(_filePath);
            byte[] json = ProtectedData.Unprotect(
                encrypted,
                null,
                DataProtectionScope.CurrentUser);
            return JsonSerializer.Deserialize<Credentials>(
                Encoding.UTF8.GetString(json));
        }
        catch (CryptographicException)
        {
            return null;
        }
        catch (IOException)
        {
            return null;
        }
    }

    public void Save(Credentials credentials)
    {
        byte[] json = Encoding.UTF8.GetBytes(
            JsonSerializer.Serialize(credentials));
        byte[] encrypted = ProtectedData.Protect(
            json,
            null,
            DataProtectionScope.CurrentUser);
        File.WriteAllBytes(_filePath, encrypted);
    }

    public void Delete()
    {
        if (File.Exists(_filePath))
        {
            File.Delete(_filePath);
        }
    }
}
