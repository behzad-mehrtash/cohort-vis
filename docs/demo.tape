Output docs/demo.gif

Set Shell "bash"
Set FontSize 24
Set Width 1200
Set Height 720
Set TypingSpeed 35ms
Set Theme { "name": "Catppuccin Mocha", "black": "#1e1e2e", "red": "#f38ba8", "green": "#a6e3a1", "yellow": "#f9e2af", "blue": "#89b4fa", "magenta": "#cba6f7", "cyan": "#94e2d5", "white": "#cdd6f4", "brightBlack": "#585b70", "brightRed": "#f38ba8", "brightGreen": "#a6e3a1", "brightYellow": "#f9e2af", "brightBlue": "#89b4fa", "brightMagenta": "#cba6f7", "brightCyan": "#94e2d5", "brightWhite": "#ffffff", "background": "#1e1e2e", "foreground": "#cdd6f4", "selection": "#585b70", "cursor": "#f5e0dc" }

Type ".venv/bin/cohort-vis matrix examples/sample_events.csv -o /tmp/cohort-vis-demo-matrix.csv --values ratio"
Enter
Sleep 2s

Type "head -n 6 /tmp/cohort-vis-demo-matrix.csv"
Enter
Sleep 3s

Type ".venv/bin/cohort-vis heatmap examples/sample_events.csv -o /tmp/cohort-vis-demo-heatmap.png"
Enter
Sleep 5s
