using System;
using System.IO;
using System.Drawing;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Accessibility;
using System.Reflection;
using System.Diagnostics;

[assembly: AssemblyProduct("ClassicSpeech Custom Labels Test Fixture")]
[assembly: AssemblyTitle("ClassicSpeech Custom Labels Test Fixture")]
[assembly: AssemblyCompany("ClassicSpeech Project")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

// No NVDA dependencies. Probe mode runs in a separate process from the provider.
static class Native {
    [DllImport("user32.dll")] public static extern int SetWindowLong(IntPtr h, int n, int value);
    [DllImport("user32.dll")] public static extern int GetDlgCtrlID(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr GetParent(IntPtr h);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, System.Text.StringBuilder text, int length);
    public static string ClassName(IntPtr h) {
        System.Text.StringBuilder text = new System.Text.StringBuilder(256);
        if (GetClassName(h, text, text.Capacity) == 0) throw new Exception("GetClassName failed");
        return text.ToString();
    }
    public delegate bool EnumProc(IntPtr h, IntPtr p);
    [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h, EnumProc fn, IntPtr p);
    [DllImport("oleacc.dll")] public static extern int AccessibleObjectFromWindow(IntPtr h, uint obj, ref Guid iid, [MarshalAs(UnmanagedType.Interface)] out object result);
    public static string Quote(string value) {
        return "\"" + (value ?? "").Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\r", "\\r").Replace("\n", "\\n") + "\"";
    }
    static string LabeledBy(IAccessible acc) {
        try {
            object label = acc.accNavigate(0x1003, 0);
            return label == null || (label is int && (int)label == 0) ? "absent" : "present";
        } catch (COMException e) { return e.ErrorCode.ToString("X8"); }
        catch (ArgumentException e) { return Marshal.GetHRForException(e).ToString("X8"); }
    }
    public static int Probe(IntPtr root) {
        List<string> rows = new List<string>();
        EnumChildWindows(root, delegate(IntPtr h, IntPtr unused) {
            object result = null;
            try {
                Guid iid = new Guid("618736E0-3C3D-11CF-810C-00AA00389B71");
                int hr = AccessibleObjectFromWindow(h, 0xFFFFFFFC, ref iid, out result);
                if (hr != 0 || result == null) throw new Exception("AccessibleObjectFromWindow HRESULT " + hr);
                IAccessible acc = (IAccessible)result;
                int x, y, w, hgt;
                acc.accLocation(out x, out y, out w, out hgt, 0);
                rows.Add("{\"hwnd\":" + h.ToInt64() + ",\"id\":" + GetDlgCtrlID(h) + ",\"parent_id\":" + GetDlgCtrlID(GetParent(h)) + ",\"class\":" + Quote(ClassName(h)) + ",\"parent_hwnd\":" + GetParent(h).ToInt64() + ",\"parent_class\":" + Quote(ClassName(GetParent(h))) + ",\"name\":" + Quote(acc.get_accName(0)) + ",\"role\":" + Convert.ToInt32(acc.get_accRole(0)) + ",\"state\":" + Convert.ToInt32(acc.get_accState(0)) + ",\"action\":" + Quote(acc.get_accDefaultAction(0)) + ",\"bounds\":[" + x + "," + y + "," + w + "," + hgt + "],\"labeled_by\":" + Quote(LabeledBy(acc)) + "}");
            } catch (Exception e) { rows.Add("{\"error\":" + Quote(e.Message) + "}"); }
            finally { if (result != null && Marshal.IsComObject(result)) Marshal.ReleaseComObject(result); }
            return true;
        }, IntPtr.Zero);
        Console.WriteLine("[" + String.Join(",", rows.ToArray()) + "]");
        return 0;
    }
}
class UnnamedButton : Button {
    public bool NativeNamed;
    public bool ProviderSplitRole;
    protected override AccessibleObject CreateAccessibilityInstance() { return new UnnamedAO(this, base.CreateAccessibilityInstance()); }
    class UnnamedAO : Control.ControlAccessibleObject {
        UnnamedButton owner;
        AccessibleObject original;
        public UnnamedAO(UnnamedButton b, AccessibleObject native) : base(b) { owner = b; original = native; }
        public override string Name { get { return owner.NativeNamed ? "Native Start task" : ""; } set {} }
        public override AccessibleRole Role { get { return owner.ProviderSplitRole ? (AccessibleRole)62 : original.Role; } }
        public override AccessibleStates State { get { return original.State; } }
        public override string DefaultAction { get { return original.DefaultAction; } }
        public override void DoDefaultAction() { original.DoDefaultAction(); }
    }
    public void ExposeName() { NativeNamed = true; AccessibilityNotifyClients(AccessibleEvents.NameChange, -1); }
}
class UnnamedCheck : CheckBox {
    protected override AccessibleObject CreateAccessibilityInstance() { return new UnnamedAO(this); }
    class UnnamedAO : CheckBox.CheckBoxAccessibleObject {
        public UnnamedAO(UnnamedCheck c) : base(c) {}
        public override string Name { get { return ""; } set {} }
    }
}
class PaintPanel : Panel {
    protected override void OnPaint(PaintEventArgs e) {
        base.OnPaint(e);
        e.Graphics.DrawString("Paint-only clue: Archive", Font, Brushes.Black, 25, 190);
    }
}
class FixtureForm : Form {
    Dictionary<Control,int> ids = new Dictionary<Control,int>();
    UnnamedButton primary;
    UnnamedCheck check;
    string ready, command;
    Timer timer;
    bool hidden;
    public FixtureForm(string[] args) {
        hidden = Array.IndexOf(args, "--hidden") >= 0;
        bool alternate = Array.IndexOf(args, "--alternate") >= 0;
        ready = Value(args, "--ready"); command = Value(args, "--command");
        Text = alternate ? "Custom label fixture - moved title" : "Custom label fixture";
        StartPosition = FormStartPosition.Manual;
        Location = alternate ? new Point(160, 180) : new Point(40, 40);
        ClientSize = new Size(850, 650);
        Add(this, new Label(), 10, "Tab order: primary action, checkbox, secondary action, ambiguous, painted, named, update, toggle, Close.", 15, 10, 820, 45);
        GroupBox a = new GroupBox();
        Add(this, a, 100, "Container A - task", alternate ? 425 : 15, 65, 395, 290);
        PaintPanel b = new PaintPanel(); b.AccessibleName = "Container B - alternate tasks";
        Add(this, b, 200, "", alternate ? 15 : 425, 65, 395, 350);
        Add(a, new Label(), 110, "Start task", 34, 25, 72, 24);
        primary = new UnnamedButton(); Add(a, primary, 101, "", 25, 55, 90, 30);
        check = new UnnamedCheck(); Add(a, check, 102, "", 25, 110, 25, 30);
        Add(a, new Label(), 111, "Enable alerts", 65, 113, 90, 25);
        UnnamedButton split = new UnnamedButton(); split.ProviderSplitRole = true;
        Add(a, new Label(), 112, "More tasks", 34, 168, 72, 24);
        Add(a, split, 106, "", 25, 198, 90, 30); split.TabStop = false; // provider-role probe only
        UnnamedButton described = new UnnamedButton();
        described.AccessibleDescription = "Pause task";
        Add(a, described, 107, "", 210, 198, 90, 30);
        Add(b, new UnnamedButton(), 101, "", 25, 10, 90, 30);
        Add(b, new Label(), 210, "Stop task", 34, 45, 72, 24);
        Add(b, new Label(), 211, "Left", 65, 110, 50, 30);
        Add(b, new UnnamedButton(), 103, "", 135, 110, 70, 30);
        Add(b, new Label(), 212, "Right", 225, 110, 50, 30);
        Add(b, new UnnamedButton(), 104, "", 25, 225, 90, 30);
        Add(b, new Button(), 105, "Already named action", 25, 280, 250, 30);
        GroupBox bad = new GroupBox();
        Add(this, bad, 300, "Unsupported identities (last in tab order)", 15, 480, 805, 100);
        Add(bad, new UnnamedButton(), 999, "", 20, 30, 90, 30);
        Add(bad, new UnnamedButton(), 999, "", 130, 30, 90, 30);
        Add(bad, new UnnamedButton(), 0, "", 240, 30, 90, 30);
        Button update = new Button(); Add(this, update, 401, "Expose native action name", 15, 425, 250, 30);
        update.Click += delegate { primary.ExposeName(); };
        Button toggle = new Button(); Add(this, toggle, 402, "Toggle alerts state", 285, 425, 220, 30);
        toggle.Click += delegate { check.Checked = !check.Checked; };
        Button close = new Button(); Add(this, close, 403, "Close fixture", 525, 425, 200, 30);
        close.Click += delegate { Close(); };
        // Explicit stable keyboard order, independent of geometry or creation order.
        a.TabIndex = 1; b.TabIndex = 2; update.TabIndex = 3; toggle.TabIndex = 4; close.TabIndex = 5; bad.TabIndex = 6;
        if (alternate) { b.Controls.SetChildIndex(b.Controls[0], b.Controls.Count - 1); }
        ForceHandles(this);
        timer = new Timer(); timer.Interval = 50;
        timer.Tick += delegate {
            if (command != null && File.Exists(command)) {
                string cmd = File.ReadAllText(command).Trim(); File.Delete(command);
                if (cmd == "named") primary.ExposeName();
                else if (cmd == "toggle") check.Checked = !check.Checked;
                else if (cmd == "exit") { Close(); Application.ExitThread(); }
            }
        };
        timer.Start();
        if (ready != null) File.WriteAllText(ready, Handle.ToInt64().ToString());
    }
    static string Value(string[] args, string name) { int i = Array.IndexOf(args, name); return i >= 0 && i+1 < args.Length ? args[i+1] : null; }
    void Add(Control parent, Control c, int id, string text, int x, int y, int w, int h) {
        c.Text = text; c.SetBounds(x,y,w,h); c.TabIndex = parent.Controls.Count;
        if (c is Label) c.TabStop = false;
        ids[c] = id; parent.Controls.Add(c);
    }
    void ForceHandles(Control c) {
        IntPtr h = c.Handle;
        if (ids.ContainsKey(c)) Native.SetWindowLong(h, -12, ids[c]);
        foreach (Control child in c.Controls) ForceHandles(child);
    }
    protected override bool ShowWithoutActivation { get { return hidden; } }
    protected override void Dispose(bool disposing) { if (disposing && timer != null) timer.Dispose(); base.Dispose(disposing); }
}
static class Program {
    [STAThread] static int Main(string[] args) {
        if (args.Length == 1 && args[0] == "--metadata") {
            FileVersionInfo info = FileVersionInfo.GetVersionInfo(Assembly.GetExecutingAssembly().Location);
            Console.WriteLine("{\"product\":" + Native.Quote(info.ProductName) + ",\"title\":" + Native.Quote(info.FileDescription) + ",\"company\":" + Native.Quote(info.CompanyName) + "}");
            return 0;
        }
        if (args.Length == 2 && args[0] == "--probe") return Native.Probe(new IntPtr(Int64.Parse(args[1])));
        Application.EnableVisualStyles();
        using (FixtureForm form = new FixtureForm(args)) {
            if (Array.IndexOf(args, "--hidden") >= 0) Application.Run();
            else Application.Run(form);
        }
        return 0;
    }
}
