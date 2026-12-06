// Silent Hill 4: The Room (Xbox) Recomp - standalone PC settings editor.
// Build: csc /target:winexe /out:config.exe /r:System.Windows.Forms.dll /r:System.Drawing.dll config.cs
// Edits settings.toml beside this exe, preserving unknown keys, tables and comments.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text;
using System.Windows.Forms;

class Config : Form
{
    const string FileName = "settings.toml";
    readonly string path;
    readonly Dictionary<string, string> values = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
    readonly List<string> lines = new List<string>();

    Label lbl(string text, int y) { var l = new Label { Text = text, Left = 20, Top = y + 3, Width = 190 }; Controls.Add(l); return l; }
    ComboBox combo(string key, string[] items, string current, int y)
    {
        var c = new ComboBox { Left = 215, Top = y, Width = 200, DropDownStyle = ComboBoxStyle.DropDownList };
        c.Items.AddRange(items);
        c.SelectedItem = items.Contains(current) ? current : items[0];
        Controls.Add(c); values[key] = c.SelectedItem.ToString();
        c.SelectedIndexChanged += (s, e) => values[key] = c.SelectedItem.ToString();
        return c;
    }
    NumericUpDown num(string key, int val, int min, int max, int y)
    {
        var n = new NumericUpDown { Left = 215, Top = y, Width = 200, Minimum = min, Maximum = max, Value = Math.Max(min, Math.Min(max, val)) };
        Controls.Add(n); values[key] = ((int)n.Value).ToString();
        n.ValueChanged += (s, e) => values[key] = ((int)n.Value).ToString();
        return n;
    }
    CheckBox check(string key, bool val, int y)
    {
        var c = new CheckBox { Left = 215, Top = y + 2, Width = 200, Checked = val };
        Controls.Add(c); values[key] = val ? "true" : "false";
        c.CheckedChanged += (s, e) => values[key] = c.Checked ? "true" : "false";
        return c;
    }

    Config()
    {
        if (ProcessRunning("sh4.exe"))
        {
            MessageBox.Show("Close sh4.exe first.\nThe game reads settings.toml only at launch and its in-game menu overwrites changes made while it runs.",
                            "Silent Hill 4", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            Environment.Exit(0);
        }
        path = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, FileName);
        Text = "Silent Hill 4: The Room - PC Settings";
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        ClientSize = new Size(470, 570);

        if (File.Exists(path))
        {
            bool section = false;
            foreach (var raw in File.ReadAllLines(path))
            {
                lines.Add(raw);
                var s = raw.Trim();
                if (s.StartsWith("[")) { section = true; continue; }
                if (section || s.Length == 0 || s[0] == '#') continue;
                int eq = s.IndexOf('=');
                if (eq < 0) continue;
                string key = s.Substring(0, eq).Trim();
                string val = StripComment(s.Substring(eq + 1).Trim());
                values[key] = val;
            }
        }

        int y = 20;
        var info = new Label { Left = 20, Top = y, Width = 430, Text = "Edits settings.toml beside this exe. The game reads it at launch; close the game first.", ForeColor = Color.DimGray };
        Controls.Add(info); y += 28;

        lbl("Display mode", y); combo("display_mode", new[] { "fullscreen", "borderless", "windowed" }, Get("display_mode", "borderless"), y); y += 30;
        lbl("Aspect", y); combo("aspect", new[] { "auto", "4:3", "16:9", "screen" }, Get("aspect", "auto"), y); y += 30;
        lbl("Render scale (%)", y); num("render_percent", GetInt("render_percent", 100), 50, 200, y); y += 30;
        lbl("Frame rate cap", y); num("fps_cap", GetInt("fps_cap", 30), 0, 240, y); y += 30;
        lbl("MSAA", y); combo("msaa", new[] { "off", "msaa2", "msaa4", "msaa8" }, Get("msaa", "msaa4"), y); y += 30;
        lbl("FXAA", y); combo("fxaa", new[] { "false", "true" }, Get("fxaa", "false"), y); y += 30;
        lbl("SMAA", y); combo("smaa", new[] { "false", "true" }, Get("smaa", "true"), y); y += 30;
        lbl("Sharpen (%)", y); num("sharpen", GetInt("sharpen", 0), 0, 100, y); y += 30;
        lbl("CRT effect (%)", y); num("crt", GetInt("crt", 0), 0, 100, y); y += 30;
        lbl("Renderer", y); combo("renderer", new[] { "d3d12", "d3d11" }, Get("renderer", "d3d12"), y); y += 30;
        lbl("Anisotropic filtering", y); num("anisotropic_filtering", GetInt("anisotropic_filtering", 8), 0, 16, y); y += 30;
        lbl("Sharp 2D / HUD", y); check("sharp_2d", Get("sharp_2d", "true") == "true", y); y += 30;
        lbl("Enhanced world textures", y); check("world_textures", Get("world_textures", "true") == "true", y); y += 30;
        lbl("Show FPS", y); check("show_fps", Get("show_fps", "false") == "true", y); y += 30;

        var save = new Button { Text = "Save", Left = 215, Top = y + 12, Width = 100 };
        save.Click += (s, e) => { Save(); Close(); };
        Controls.Add(save);
        var cancel = new Button { Text = "Cancel", Left = 325, Top = y + 12, Width = 90 };
        cancel.Click += (s, e) => Close();
        Controls.Add(cancel);
    }

    static bool ProcessRunning(string name)
    {
        var procs = System.Diagnostics.Process.GetProcessesByName(System.IO.Path.GetFileNameWithoutExtension(name));
        foreach (var p in procs) { p.Dispose(); return true; }
        return false;
    }

    string Get(string key, string fallback) { string v; return values.TryGetValue(key, out v) ? v : fallback; }
    int GetInt(string key, int fallback) { int v; int.TryParse(Get(key, fallback.ToString()), out v); return v; }
    static string StripComment(string s)
    {
        // a quoted string may contain '#'
        bool q = false;
        for (int i = 0; i < s.Length; i++)
        {
            if (s[i] == '"') q = !q;
            else if (s[i] == '#' && !q) return s.Substring(0, i).Trim();
        }
        return s;
    }

    void Save()
    {
        // The game loads settings.toml once at launch. If it is running, its F1 menu would
        // write its stale in-memory copy straight back over what we save here.
        if (ProcessRunning("sh4.exe"))
        {
            MessageBox.Show("Close sh4.exe before saving settings.\nThe game reads settings.toml only at launch, and its in-game menu would overwrite these changes.",
                            "Silent Hill 4", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        // rewrite only known keys, in place; unknown keys, tables, arrays and comments survive untouched
        var outLines = new List<string>();
        var done = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        bool inSection = false;
        foreach (var raw in lines)
        {
            var s = raw.Trim();
            if (s.StartsWith("[")) { inSection = true; outLines.Add(raw); continue; }
            if (s.Length == 0 || s[0] == '#') { outLines.Add(raw); continue; }
            int eq = s.IndexOf('=');
            if (eq < 0 || inSection) { outLines.Add(raw); continue; }
            string key = s.Substring(0, eq).Trim();
            string v;
            if (values.TryGetValue(key, out v))
            {
                string comment = "";
                string rhs = s.Substring(eq + 1).Trim();
                int hash = rhs.IndexOf('#');
                if (hash >= 0) comment = " " + rhs.Substring(hash).TrimEnd();
                outLines.Add(key + " = " + v + comment);
                done.Add(key);
            }
            else outLines.Add(raw);
        }
        // add keys that were missing from the file (all host keys are top level)
        foreach (var kv in values)
            if (!done.Contains(kv.Key) && !kv.Key.Contains('.'))
                outLines.Insert(Math.Min(outLines.Count, FindInsertionPoint()), kv.Key + " = " + kv.Value);

        var tmp = path + ".tmp";
        File.WriteAllText(tmp, string.Join("\r\n", outLines) + "\r\n", new UTF8Encoding(false));
        File.Copy(tmp, path, true);
        File.Delete(tmp);
        MessageBox.Show("Saved " + FileName + ".\nStart sh4.exe to apply.", "Silent Hill 4", MessageBoxButtons.OK, MessageBoxIcon.Information);
    }

    int FindInsertionPoint()
    {
        for (int i = 0; i < lines.Count; i++)
            if (lines[i].Trim().StartsWith("[")) return i;
        return lines.Count;
    }

    [STAThread]
    static void Main()
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Config());
    }
}
