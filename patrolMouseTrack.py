import matplotlib.pyplot as plt
import matplotlib.animation as animation
from raw_mouse import RawInputMouse

win_width, win_height = 400, 400
center_x, center_y = win_width // 2, win_height // 2

positions = [(0, 0)]
max_length = 300

rim = RawInputMouse()
rim.start()

fig = plt.figure(figsize=(4,4), dpi=100)
manager = plt.get_current_fig_manager()
plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
ax = plt.gca()
ax.set_xlim(0, win_width)
ax.set_ylim(0, win_height)
ax.invert_yaxis()
ax.axis('off')

line, = ax.plot([], [], 'go-', markersize=3)
current_dot, = ax.plot([center_x], [center_y], 'ro', markersize=6)

def set_always_on_top():
    try:
        root = manager.window
        root.attributes('-topmost', True)
        screen_w, screen_h = manager.window.winfo_screenwidth(), manager.window.winfo_screenheight()
        root.geometry(f"{win_width}x{win_height}+{(screen_w - win_width)//2}+{(screen_h - win_height)//2}")
    except Exception as e:
        print("Error always on top:", e)

fig.canvas.manager.window.after(100, set_always_on_top)

def update(frame):
    dx, dy = rim.get_move()
    if dx != 0 or dy != 0:
        last_x, last_y = positions[-1]
        new_x = last_x - dx
        new_y = last_y - dy
        positions.append((new_x, new_y))
        if len(positions) > max_length:
            positions.pop(0)

    xs = [center_x + (x - positions[-1][0]) for x, y in positions]
    ys = [center_y + (y - positions[-1][1]) for x, y in positions]

    line.set_data(xs, ys)
    current_dot.set_data([center_x], [center_y])
    return line, current_dot

ani = animation.FuncAnimation(fig, update, interval=10, blit=True)
plt.show()

rim.stop()
