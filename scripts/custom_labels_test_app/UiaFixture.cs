// External WPF provider for the Smart Labels UIA relation smoke only.
using System;
using System.IO;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Automation.Peers;
using System.Windows.Controls;
using System.Windows.Interop;

class UnnamedUiaButton : Button {
    protected override AutomationPeer OnCreateAutomationPeer() { return new Peer(this); }
    class Peer : ButtonAutomationPeer {
        public Peer(Button button) : base(button) {}
        // WPF normally uses LabeledBy to compute a nonempty Name. Expose the
        // two properties independently to qualify a nameless target with a link.
        protected override string GetNameCore() { return ""; }
    }
}

static class UiaFixture {
    [STAThread]
    static void Main(string[] args) {
        Application app = new Application();
        Window window = new Window { Title = "ClassicSpeech UIA relation fixture", ShowActivated = false,
            ShowInTaskbar = false, WindowStartupLocation = WindowStartupLocation.Manual,
            Left = SystemParameters.VirtualScreenLeft - 600, Top = SystemParameters.VirtualScreenTop,
            Width = 450, Height = 300 };
        AutomationProperties.SetAutomationId(window, "relation-dialog");
        Canvas panel = new Canvas();
        window.Content = panel;
        TextBlock label = new TextBlock { Text = "Explicit task label" };
        AutomationProperties.SetAutomationId(label, "relation-label");
        Canvas.SetLeft(label, 240); Canvas.SetTop(label, 160); panel.Children.Add(label);
        UnnamedUiaButton target = new UnnamedUiaButton { Width = 65, Height = 25 };
        AutomationProperties.SetAutomationId(target, "relation-target");
        AutomationProperties.SetLabeledBy(target, label);
        Canvas.SetLeft(target, 20); Canvas.SetTop(target, 20); panel.Children.Add(target);
        window.Loaded += delegate { File.WriteAllText(args[0], new WindowInteropHelper(window).Handle.ToInt64().ToString()); };
        app.Run(window);
    }
}
