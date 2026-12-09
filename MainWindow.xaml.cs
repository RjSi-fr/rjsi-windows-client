using Microsoft.Web.WebView2.Core;
using System.Windows;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Media;

namespace RjSiWindowsClient;

public partial class MainWindow
{
    private readonly CredentialsStore _credentials = new();
    private bool _credentialsApplied;
    private readonly Uri[] _loginUrls =
    [
        new("https://rjsi.fr/"),
        new("https://rjsi.fr/index.php")
    ];
    private int _loginUrlIndex;
    private string? _loginMethod;

    public MainWindow()
    {
        InitializeComponent();
        Version version = Assembly.GetExecutingAssembly().GetName().Version ?? new Version(1, 0, 5);
        VersionText.Text = $"Version {version.Major}.{version.Minor}.{version.Build}";
        Loaded += MainWindow_Loaded;
    }

    private async void MainWindow_Loaded(object sender, RoutedEventArgs e)
    {
        try
        {
            string webViewData = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "RjSi",
                "WebView2");
            Directory.CreateDirectory(webViewData);
            CoreWebView2Environment environment =
                await CoreWebView2Environment.CreateAsync(null, webViewData);
            await WebView.EnsureCoreWebView2Async(environment);
            WebView.CoreWebView2.NavigationStarting += CoreWebView2_NavigationStarting;
            WebView.CoreWebView2.NavigationCompleted += CoreWebView2_NavigationCompleted;
            WebView.CoreWebView2.NewWindowRequested += CoreWebView2_NewWindowRequested;
            WebView.CoreWebView2.ServerCertificateErrorDetected += CoreWebView2_ServerCertificateErrorDetected;

            Credentials? credentials = _credentials.Load();
            if (credentials is not null)
            {
                UsernameBox.Text = credentials.Username;
                PasswordBox.Password = credentials.Password;
                AutoLoginCheckBox.IsChecked = credentials.AutoLogin;
                StatusText.Text = "Identifiants enregistrés sur cet ordinateur.";
            }

            LoginPreference? preference = _credentials.LoadPreference();
            _loginMethod = preference?.Method;

            StatusText.Text = "Chargement de rjsi.fr...";
            WebView.CoreWebView2.Navigate(_loginUrls[_loginUrlIndex].AbsoluteUri);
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
            TryNextLoginUrl();
            return;
        }

        Uri? uri = WebView.Source;
        if (!IsRjsiDomain(uri))
        {
            return;
        }

        StatusText.Text = "Site RjSi chargé.";

        Credentials? credentials = _credentials.Load();
        ApplyRememberedLoginMethod();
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
                'input[placeholder*=\"Email\" i]', 'input[placeholder*=\"utilisateur\" i]',
                'input[placeholder*=\"e-mail\" i]'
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

    private void CoreWebView2_NavigationStarting(object? sender, CoreWebView2NavigationStartingEventArgs e)
    {
        if (Uri.TryCreate(e.Uri, UriKind.Absolute, out Uri? uri) &&
            IsRjsiDomain(uri))
        {
            StatusText.Text = "Chargement de rjsi.fr...";
        }
        else
        {
            StatusText.Text = "Chargement de la page de connexion...";
        }

        string host = uri?.Host.ToLowerInvariant() ?? "";
        if (host == "accounts.google.com" ||
            host.EndsWith(".google.com", StringComparison.Ordinal))
        {
            RememberLoginMethod("google");
        }
        else if (host == "login.microsoftonline.com" ||
                 host == "login.live.com" ||
                 host.EndsWith(".microsoft.com", StringComparison.Ordinal) ||
                 host.EndsWith(".microsoftonline.com", StringComparison.Ordinal))
        {
            RememberLoginMethod("microsoft");
        }
    }

    private void CoreWebView2_ServerCertificateErrorDetected(
        object? sender,
        CoreWebView2ServerCertificateErrorDetectedEventArgs e)
    {
        StatusText.Text =
            $"Erreur de certificat sur rjsi.fr : {e.ErrorStatus}. " +
            "Ouvrez le site dans votre navigateur.";
        e.Action = CoreWebView2ServerCertificateErrorAction.Cancel;
    }

    private void TryNextLoginUrl()
    {
        _loginUrlIndex++;
        if (_loginUrlIndex < _loginUrls.Length)
        {
            StatusText.Text = "Nouvelle tentative de connexion à rjsi.fr...";
            WebView.CoreWebView2.Navigate(_loginUrls[_loginUrlIndex].AbsoluteUri);
            return;
        }

        StatusText.Text =
            "Impossible de charger rjsi.fr. Vérifiez votre connexion Internet " +
            "et ouvrez le site dans votre navigateur.";
    }

    private void CoreWebView2_NewWindowRequested(object? sender, CoreWebView2NewWindowRequestedEventArgs e)
    {
        if (Uri.TryCreate(e.Uri, UriKind.Absolute, out Uri? uri) &&
            IsRjsiDomain(uri))
        {
            WebView.CoreWebView2.Navigate(e.Uri);
            e.Handled = true;
        }
        else
        {
            Process.Start(new ProcessStartInfo
            {
                FileName = e.Uri,
                UseShellExecute = true
            });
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
        RememberLoginMethod("email");
        _credentialsApplied = false;
        StatusText.Text = "Identifiants enregistrés et chiffrés.";
        WebView.CoreWebView2.Reload();
    }

    private async void DeleteButton_Click(object sender, RoutedEventArgs e)
    {
        _credentials.Delete();
        UsernameBox.Clear();
        PasswordBox.Clear();
        AutoLoginCheckBox.IsChecked = false;
        _credentialsApplied = false;
        _loginMethod = null;

        try
        {
            WebView.CoreWebView2.CookieManager.DeleteAllCookies();
            await WebView.CoreWebView2.Profile.ClearBrowsingDataAsync();
        }
        catch (Exception ex)
        {
            StatusText.Text = $"Identifiants supprimés, erreur de réinitialisation du site : {ex.Message}";
        }

        StatusText.Text = "Informations de connexion réinitialisées.";
        SettingsOverlay.Visibility = Visibility.Collapsed;
        WebView.CoreWebView2.Navigate("https://rjsi.fr/");
    }

    private void ReloadButton_Click(object sender, RoutedEventArgs e)
    {
        _loginUrlIndex = 0;
        _credentialsApplied = false;
        StatusText.Text = "Rechargement de rjsi.fr...";
        WebView.CoreWebView2.Navigate(_loginUrls[_loginUrlIndex].AbsoluteUri);
    }

    private void BrowserButton_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            Process.Start(new ProcessStartInfo
            {
                FileName = "https://rjsi.fr/",
                UseShellExecute = true
            });
        }
        catch (Exception ex)
        {
            StatusText.Text = $"Impossible d'ouvrir le navigateur : {ex.Message}";
        }
    }

    private void SettingsButton_Click(object sender, RoutedEventArgs e)
    {
        e.Handled = true;
        AboutOverlay.Visibility = Visibility.Collapsed;
        SettingsOverlay.Visibility =
            SettingsOverlay.Visibility == Visibility.Visible
                ? Visibility.Collapsed
                : Visibility.Visible;
    }

    private void AboutButton_Click(object sender, RoutedEventArgs e)
    {
        e.Handled = true;
        SettingsOverlay.Visibility = Visibility.Collapsed;
        AboutOverlay.Visibility =
            AboutOverlay.Visibility == Visibility.Visible
                ? Visibility.Collapsed
                : Visibility.Visible;
    }

    private void CloseAboutButton_Click(object sender, RoutedEventArgs e)
    {
        AboutOverlay.Visibility = Visibility.Collapsed;
    }

    private void TitleBar_MouseLeftButtonDown(object sender, System.Windows.Input.MouseButtonEventArgs e)
    {
        if (e.OriginalSource is System.Windows.DependencyObject source)
        {
            while (source is not null)
            {
                if (source is System.Windows.Controls.Button ||
                    source is System.Windows.Controls.Border border &&
                    !ReferenceEquals(border, sender))
                {
                    return;
                }
                source = VisualTreeHelper.GetParent(source);
            }
        }

        if (e.ClickCount == 2)
        {
            WindowState = WindowState == WindowState.Maximized
                ? WindowState.Normal
                : WindowState.Maximized;
        }
        else
        {
            DragMove();
        }
    }

    private void MinimizeButton_Click(object sender, RoutedEventArgs e)
    {
        WindowState = WindowState.Minimized;
    }

    private void MaximizeButton_Click(object sender, RoutedEventArgs e)
    {
        WindowState = WindowState == WindowState.Maximized
            ? WindowState.Normal
            : WindowState.Maximized;
    }

    private void CloseButton_Click(object sender, RoutedEventArgs e)
    {
        Close();
    }

    private void RememberLoginMethod(string method)
    {
        _loginMethod = method;
        _credentials.SavePreference(method);
    }

    private async void ApplyRememberedLoginMethod()
    {
        if (string.IsNullOrWhiteSpace(_loginMethod) ||
            WebView.CoreWebView2 is null)
        {
            return;
        }

        string script;
        if (_loginMethod == "google")
        {
            script =
                """
                (() => {
                  const elements = [...document.querySelectorAll('button,a,[role=button]')];
                  const element = elements.find(el =>
                    (el.textContent || '').toLowerCase().includes('google')
                  );
                  if (element) { element.click(); return true; }
                  return false;
                })()
                """;
        }
        else if (_loginMethod == "microsoft")
        {
            script =
                """
                (() => {
                  const elements = [...document.querySelectorAll('button,a,[role=button]')];
                  const element = elements.find(el =>
                    (el.textContent || '').toLowerCase().includes('microsoft') ||
                    (el.textContent || '').toLowerCase().includes('azure')
                  );
                  if (element) { element.click(); return true; }
                  return false;
                })()
                """;
        }
        else
        {
            return;
        }

        await WebView.CoreWebView2.ExecuteScriptAsync(script);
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