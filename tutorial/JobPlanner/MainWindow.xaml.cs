using System;
using System.Globalization;
using Microsoft.UI.Xaml;
using Windows.Graphics;

namespace JobPlanner;

public sealed partial class MainWindow : Window
{
    public MainWindow()
    {
        InitializeComponent();
        AppWindow.Resize(new SizeInt32(760, 700));
        Operation.ItemsSource = Enum.GetNames<M_operation>();
        Operation.SelectionChanged += (_, _) => Refresh();
        // NumberBox updates Text after raising ValueChanged on a spin.
        Parts.ValueChanged += (_, _) => DispatcherQueue.TryEnqueue(Refresh);
        Parts.LostFocus += (_, _) => DispatcherQueue.TryEnqueue(Refresh);
        Reset(this, new RoutedEventArgs());
    }

    private void Reset(object sender, RoutedEventArgs args)
    {
        Operation.SelectedItem = nameof(M_operation.Pocket);
        Parts.Value = 8;
        Parts.Text = "8";
        Refresh();
    }

    private void Refresh()
    {
        if (Operation.SelectedItem is not string selection) return;
        if (!int.TryParse(Parts.Text, NumberStyles.Integer, CultureInfo.CurrentCulture, out int count))
        {
            ShowError("Enter a whole number of parts.");
            return;
        }
        try
        {
            M_operation kind = Enum.Parse<M_operation>(selection);
            int single = NameLangApi.fn_Estimate(count, kind, new M_single());
            int fixture = NameLangApi.fn_Estimate(count, kind, new M_fixture());
            Error.Visibility = Visibility.Collapsed;
            Results.Visibility = Visibility.Visible;
            int saving = Math.Abs(single - fixture);
            string faster = single < fixture ? "Single setup" : "Batch fixture";
            Headline.Text = saving == 0 ? "Both setups take the same time"
                : $"{faster} saves {saving} min";
            Detail.Text = $"{selection}  /  {count} {(count == 1 ? "part" : "parts")}  /  {Math.Min(single, fixture)} min minimum";
            SingleTime.Text = $"{single} min";
            FixtureTime.Text = $"{fixture} min";
            SingleBar.Maximum = FixtureBar.Maximum = Math.Max(single, fixture);
            SingleBar.Value = single;
            FixtureBar.Value = fixture;
        }
        catch (ArgumentException e)
        {
            ShowError($"Check the job inputs. {e.Message}");
        }
        catch (OverflowException)
        {
            ShowError("The estimate is too large. Reduce the batch size.");
        }
    }

    private void ShowError(string message)
    {
        Results.Visibility = Visibility.Collapsed;
        Error.Text = message;
        Error.Visibility = Visibility.Visible;
    }
}
