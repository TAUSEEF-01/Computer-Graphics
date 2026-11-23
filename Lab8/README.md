# Lab 8: Cyrus-Beck line clipping

Run from the `Computer-Graphics` folder using the workspace virtual environment:

```powershell
& '.\.venv\Scripts\python.exe' '.\Lab8\cyrus_beck.py'
```

- The clipping boundaries extend across the viewport and divide it into nine
  labeled regions. The clipping window is highlighted in blue.
- Left-click twice per line to choose `P0` and `P1`. Continue clicking pairs to
  add more lines; all earlier lines and point coordinates stay visible.
- Each original segment is drawn in gray. Its portion inside the clipping
  window is highlighted in green; a segment with no visible portion is
  reported as rejected.
- After each second point, the terminal prints `tEmax` and `tLmin`, calculated
  with the Cyrus-Beck edge-normal method from the lecture notes.
- Escape or the window close button exits.
- Clipping window: `x_min=-250`, `x_max=249`, `y_min=-200`, `y_max=199`.
  Points may be selected anywhere inside the graphics viewport.

For each edge, the program computes
`t = -N dot (P0 - PE) / (N dot (P1 - P0))`. A positive denominator updates
`tLmin`; a negative denominator updates `tEmax`. Parallel edges are skipped,
and a parallel segment outside the edge's half-plane marks the segment as
rejected. Otherwise, `tEmax > tLmin` rejects the segment and equality accepts
a single point of contact.
