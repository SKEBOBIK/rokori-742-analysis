using System.Diagnostics;
using System.Security.Cryptography;
using Microsoft.Win32;

internal static class Companion
{
    const string Site = "https://www.rokori.com";
    const string Installer = "https://setup.rokori.com/RokoriPlayerInstaller.exe";
    const string Digest = "78CE6D627945216AFE67FDFB39AB5C7FFD392B943B0567069A43D0E79691DFA5";

    static string GamePage(string id)
    {
        if (id.Length == 0) return Site + "/games";
        if (!id.All(char.IsAsciiDigit) || !ulong.TryParse(id, out var number) || number == 0)
            throw new ArgumentException("Введите положительный числовой ID игры.");
        return $"{Site}/games/{number}";
    }

    static bool HasHandler()
    {
        using var key = Registry.ClassesRoot.OpenSubKey(@"rokori\shell\open\command");
        var command = key?.GetValue(null) as string;
        return command?.StartsWith('"') == true && File.Exists(command.Split('"')[1]);
    }

    static async Task<byte[]> FetchInstaller()
    {
        using var http = new HttpClient(new HttpClientHandler { AllowAutoRedirect = false })
        {
            MaxResponseContentBufferSize = 4_194_304,
            Timeout = TimeSpan.FromSeconds(45)
        };
        var data = await http.GetByteArrayAsync(Installer).ConfigureAwait(false);
        if (Convert.ToHexString(SHA256.HashData(data)) != Digest)
            throw new InvalidDataException("Установщик изменился. Откройте страницу загрузки Rokori.");
        return data;
    }

    static void Open(string url)
    {
        try { Process.Start(new ProcessStartInfo(url) { UseShellExecute = true }); }
        catch (Exception ex) { MessageBox.Show(ex.Message, "Ошибка открытия"); }
    }

    static Form Window()
    {
        var form = new Form {
            Text = "Rokori Companion", ClientSize = new Size(480, 345),
            StartPosition = FormStartPosition.CenterScreen, MaximizeBox = false,
            FormBorderStyle = FormBorderStyle.FixedDialog, AutoScaleMode = AutoScaleMode.Dpi,
            Font = new Font("Segoe UI", 10)
        };
        var panel = new FlowLayoutPanel {
            Dock = DockStyle.Fill, Padding = new Padding(16), FlowDirection = FlowDirection.TopDown,
            WrapContents = false, AutoScroll = true
        };
        form.Controls.Add(panel);
        Button ActionButton(string title, EventHandler handler)
        {
            var button = new Button { Text = title, Width = 430, Height = 36 };
            button.Click += handler;
            panel.Controls.Add(button);
            return button;
        }
        var status = new Label { AutoSize = true };
        panel.Controls.Add(status);
        form.Activated += (_, _) => status.Text = HasHandler()
            ? "Обработчик ссылок Rokori найден" : "Установите клиент для запуска игры";
        ActionButton("Войти на сайте Rokori", (_, _) => Open(Site + "/welcome?mode=login"));
        var id = new TextBox { Width = 430, PlaceholderText = "ID игры или пустое поле для каталога" };
        panel.Controls.Add(id);
        ActionButton("Открыть игру в браузере", (_, _) => {
            try { Open(GamePage(id.Text.Trim())); }
            catch (ArgumentException ex) { MessageBox.Show(form, ex.Message); }
        });
        panel.Controls.Add(new Label { AutoSize = true, Text = "На странице игры нажмите Play и разрешите запуск." });
        ActionButton("Обновить через установщик Rokori…", async (sender, _) => {
            var button = (Button)sender!;
            button.Enabled = false;
            try
            {
                var data = await FetchInstaller();
                if (form.IsDisposed) return;
                if (MessageBox.Show(form, "Запустить проверенный установщик Rokori для Windows?",
                    "Обновление", MessageBoxButtons.YesNo, MessageBoxIcon.Question,
                    MessageBoxDefaultButton.Button2) != DialogResult.Yes) return;
                string directory = Directory.CreateTempSubdirectory("Rokori-").FullName;
                string path = Path.Combine(directory, "RokoriPlayerInstaller.exe");
                File.WriteAllBytes(path, data);
                using var file = File.OpenRead(path);
                if (Convert.ToHexString(SHA256.HashData(file)) != Digest)
                    throw new InvalidDataException("Ошибка проверки установщика.");
                Process.Start(new ProcessStartInfo(path) { UseShellExecute = true, WorkingDirectory = directory });
            }
            catch (Exception ex) { if (!form.IsDisposed) MessageBox.Show(form, ex.Message); }
            finally { if (!button.IsDisposed) button.Enabled = true; }
        });
        ActionButton("Страница загрузки Rokori", (_, _) => Open(Site + "/download"));
        return form;
    }

    [STAThread]
    static int Main(string[] args)
    {
        ApplicationConfiguration.Initialize();
        using var form = Window();
        if (args is ["--check"])
        {
            if (GamePage("59537286") != Site + "/games/59537286" || GamePage("") != Site + "/games")
                return 1;
            try { GamePage("../"); return 2; }
            catch (ArgumentException) { }
            if (!HasHandler()) return 3;
            try { FetchInstaller().GetAwaiter().GetResult(); }
            catch (Exception) { return 4; }
            return 0;
        }
        Application.Run(form);
        return 0;
    }
}
