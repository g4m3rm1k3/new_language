// Headless test doubles for the small surface used by the generated event code.
// Compile with the generated MainWindow.xaml.cs and Logic.g.cs, without WinUI.
using System;
using Microsoft.UI.Xaml;

namespace Windows.Graphics { public record SizeInt32(int Width, int Height); }
namespace Microsoft.UI.Xaml
{
    public enum Visibility { Collapsed, Visible }
    public class RoutedEventArgs : EventArgs { }
    public class Window
    {
        protected Window AppWindow => this;
        protected Window DispatcherQueue => this;
        protected void InitializeComponent() { }
        public void Resize(Windows.Graphics.SizeInt32 size) { }
        public void TryEnqueue(Action action) => action();
    }
}

namespace JobPlanner
{
    sealed class Control
    {
        public string[] ItemsSource = Array.Empty<string>();
        public int SelectedIndex;
        public object SelectedItem => ItemsSource[SelectedIndex];
        public string Text = "";
        public double Value, Maximum;
        public Visibility Visibility;
        public event Action<object, EventArgs> SelectionChanged, ValueChanged, LostFocus;
        public void Select(int index) { SelectedIndex = index; SelectionChanged?.Invoke(this, EventArgs.Empty); }
        public void Enter(string text) { Text = text; LostFocus?.Invoke(this, EventArgs.Empty); }
        public void Spin(int n) { Text = n.ToString(); Value = n; ValueChanged?.Invoke(this, EventArgs.Empty); }
    }

    public sealed partial class MainWindow
    {
        readonly Control Error = new(), Results = new(), ui_operationKind = new(), ui_intParts = new(),
            ui_stringSummary = new(), ui_stringDetail = new(), ui_intSingleTime = new(), ui_intFixtureTime = new(),
            value_intSingleTime = new(), value_intFixtureTime = new();

        void Expect(int single, int fixture, string headline)
        {
            if (Results.Visibility != Visibility.Visible || Error.Visibility != Visibility.Collapsed ||
                ui_intSingleTime.Value != single || ui_intFixtureTime.Value != fixture ||
                ui_intSingleTime.Maximum != Math.Max(single, fixture) ||
                ui_intFixtureTime.Maximum != ui_intSingleTime.Maximum ||
                ui_stringSummary.Text != headline)
                throw new Exception($"Unexpected output: {ui_stringSummary.Text} / {Error.Text}");
        }

        public static void Main()
        {
            var view = new MainWindow();
            view.Expect(62, 50, "Batch fixture saves 12 min");
            view.ui_intParts.Spin(9);
            view.Expect(69, 54, "Batch fixture saves 15 min");
            view.ui_operationKind.Select((int)M_operation.Drill);
            view.Expect(24, 27, "Single setup saves 3 min");
            view.ui_intParts.Enter("12");
            view.Expect(30, 30, "Both setups take the same time");
            foreach (var invalid in new[] { "0", "1001", "bad", "" })
            {
                view.ui_intParts.Enter(invalid);
                if (view.Error.Visibility != Visibility.Visible || view.Results.Visibility != Visibility.Collapsed)
                    throw new Exception("Expected a validation message without stale results");
            }
            view.Click_reset(view, new RoutedEventArgs());
            view.Expect(62, 50, "Batch fixture saves 12 min");
            Console.WriteLine("ok");
        }
    }
}
