from mouse_hook import MouseHook
import time

mouse = MouseHook()
mouse.start()

try:
    while True:
        dx, dy = mouse.get_move()
        if dx or dy:
            print(f"Movimiento: dx={dx}, dy={dy}")
        time.sleep(0.01)
except KeyboardInterrupt:
    mouse.stop()
