using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace RjSiWindowsClient;

public sealed record Credentials(string Username, string Password, bool AutoLogin);
public sealed record LoginPreference(string Method);

public sealed class CredentialsStore
{
    private readonly string _filePath;
    private readonly string _loginPreferencePath;

    public CredentialsStore()
    {
        string directory = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "RjSi");
        Directory.CreateDirectory(directory);
        _filePath = Path.Combine(directory, "credentials.dat");
        _loginPreferencePath = Path.Combine(directory, "login-preference.dat");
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
        if (File.Exists(_loginPreferencePath))
        {
            File.Delete(_loginPreferencePath);
        }
    }

    public LoginPreference? LoadPreference()
    {
        if (!File.Exists(_loginPreferencePath))
        {
            return null;
        }

        try
        {
            byte[] json = ProtectedData.Unprotect(
                File.ReadAllBytes(_loginPreferencePath),
                null,
                DataProtectionScope.CurrentUser);
            return JsonSerializer.Deserialize<LoginPreference>(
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

    public void SavePreference(string method)
    {
        byte[] json = Encoding.UTF8.GetBytes(
            JsonSerializer.Serialize(new LoginPreference(method)));
        byte[] encrypted = ProtectedData.Protect(
            json,
            null,
            DataProtectionScope.CurrentUser);
        File.WriteAllBytes(_loginPreferencePath, encrypted);
    }

    public void ClearPreference()
    {
        if (File.Exists(_loginPreferencePath))
        {
            File.Delete(_loginPreferencePath);
        }
    }
}
