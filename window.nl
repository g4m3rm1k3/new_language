target python;

using tkinter as tk;

pyWindow = tk.Tk();
pyWindow.title("Greeter");
pyEntry = tk.Entry(pyWindow);
pyEntry.pack();
pyLabel = tk.Label(pyWindow, text="Type your name");
pyLabel.pack();

handler onGreet() {
    stringName = pyEntry.get();
    pyLabel.config(text="Hello " + stringName);
}

pyButton = tk.Button(pyWindow, text="Greet", command=onGreet);
pyButton.pack();
pyWindow.mainloop();
