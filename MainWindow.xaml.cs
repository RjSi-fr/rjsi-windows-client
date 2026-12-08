using Microsoft.Web.WebView2.Core;
using System.Windows;

namespace RjSiWindowsClient;

public partial class MainWindow
{
    private readonly CredentialsStore _credentials = new();
    private bool _credentialsApplied;

    public MainWindow()
    {
        InitializeComponent();
        Loaded += MainWindow_Loaded;
    }

    private async void MainWindow_Loaded(object sender, RoutedEventArgs e)
    {
        try
        {
            await WebView.EnsureCoreWebView2Async();
            WebView.CoreWebView2.NavigationCompleted += CoreWebView2_NavigationCompleted;
            WebView.CoreWebView2.NewWindowRequested += CoreWebView2_NewWindowRequested;

            Credentials? credentials = _credentials.Load();
            if (credentials is not null)
            {
                UsernameBox.Text = credentials.Username;
                PasswordBox.Password = credentials.Password;
                AutoLoginCheckBox.IsChecked = credentials.AutoLogin;
                StatusText.Text = "Identifiants enregistrés sur cet ordinateur.";
            }

            WebView.CoreWebView2.Navigate("https://rjsi.fr/");
        }
        catch (Exception ex)
        {
            StatusText.Text = $"Impossible d'initialiser WebView2 : {ex.Message}";
        }
    }

    private async void CoreWebView2_NavigationCompleted(object? sender, CoreWebView2NavigationCompletedEventArgs e)
    {
        if (!e.IsSuccess)
        {
            StatusText.Text = "Impossible de charger rjsi.fr.";
            return;
        }

        Uri? uri = WebView.Source;
        if (!IsRjsiDomain(uri))
        {
            return;
        }

        Credentials? credentials = _credentials.Load();
        if (credentials is null || _credentialsApplied)
        {
            return;
        }

        string script =
            """
            (() => {
              const username = __USERNAME__;
              const password = __PASSWORD__;
              const candidates = [
                'input[type=email]', 'input[name*=email i]', 'input[name*=user i]',
                'input[name*=login i]', 'input[autocomplete=username]',
                'input[placeholder*=email i]', 'input[placeholder*=utilisateur i]'
              ];
              let usernameInput = null;
              for (const selector of candidates) {
                usernameInput = document.querySelector(selector);
                if (usernameInput) break;
              }
              const passwordInput = document.querySelector(
                'input[type=password], input[name*=pass i], input[autocomplete=current-password]'
              );
              if (usernameInput) {
                usernameInput.value = username;
                usernameInput.dispatchEvent(new Event('input', { bubbles: true }));
                usernameInput.dispatchEvent(new Event('change', { bubbles: true }));
              }
              if (passwordInput) {
                passwordInput.value = password;
                passwordInput.dispatchEvent(new Event('input', { bubbles: true }));
                passwordInput.dispatchEvent(new Event('change', { bubbles: true }));
              }
              if (__AUTO_LOGIN__ && usernameInput && passwordInput) {
                setTimeout(() => {
                  const form = passwordInput.closest('form');
                  if (form) {
                    const submit = form.querySelector(
                      'button[type=submit], input[type=submit], button'
                    );
                    if (submit) submit.click();
                    else form.requestSubmit();
                  }
                }, 500);
              }
              return !!(usernameInput && passwordInput);
            })()
            """;
        script = script
            .Replace("__USERNAME__", JsonEscape(credentials.Username))
            .Replace("__PASSWORD__", JsonEscape(credentials.Password))
            .Replace("__AUTO_LOGIN__", credentials.AutoLogin ? "true" : "false");

        await WebView.CoreWebView2.ExecuteScriptAsync(script);
        _credentialsApplied = true;
        StatusText.Text = credentials.AutoLogin
            ? "Connexion automatique en cours..."
            : "Identifiants préremplis.";
    }

    private void CoreWebView2_NewWindowRequested(object? sender, CoreWebView2NewWindowRequestedEventArgs e)
    {
        if (Uri.TryCreate(e.Uri, UriKind.Absolute, out Uri? uri) &&
            IsRjsiDomain(uri))
        {
            WebView.CoreWebView2.Navigate(e.Uri);
            e.Handled = true;
        }
    }

    private void SaveButton_Click(object sender, RoutedEventArgs e)
    {
        string username = UsernameBox.Text.Trim();
        if (string.IsNullOrWhiteSpace(username) || string.IsNullOrEmpty(PasswordBox.Password))
        {
            StatusText.Text = "Renseignez l'identifiant et le mot de passe.";
            return;
        }

        _credentials.Save(new Credentials(
            username,
            PasswordBox.Password,
            AutoLoginCheckBox.IsChecked == true));
        _credentialsApplied = false;
        StatusText.Text = "Identifiants enregistrés et chiffrés.";
    }

    private void DeleteButton_Click(object sender, RoutedEventArgs e)
    {
        _credentials.Delete();
        UsernameBox.Clear();
        PasswordBox.Clear();
        AutoLoginCheckBox.IsChecked = false;
        _credentialsApplied = false;
        StatusText.Text = "Identifiants supprimés.";
        WebView.CoreWebView2.Reload();
    }

    private static bool IsRjsiDomain(Uri? uri)
    {
        if (uri is null)
        {
            return false;
        }

        string host = uri.Host.ToLowerInvariant();
        return host == "rjsi.fr" ||
               host.EndsWith(".rjsi.fr", StringComparison.Ordinal);
    }

    private static string JsonEscape(string value)
    {
        return System.Text.Json.JsonSerializer.Serialize(value);
    }
}