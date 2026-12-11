/* Minimal Linux graphical guest for the A/D navigation pilot. */
#include <fcntl.h>
#include <linux/fb.h>
#include <linux/input.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <unistd.h>

enum { CELLS = 7 };
static struct fb_var_screeninfo screen;
static struct fb_fix_screeninfo layout;
static unsigned char *pixels;
static unsigned bytes_per_pixel;

static void rectangle(unsigned x, unsigned y, unsigned w, unsigned h,
                      uint32_t color)
{
    for (unsigned row = y; row < y + h; row++) {
        unsigned char *pixel = pixels + (row + screen.yoffset) * layout.line_length
                               + (x + screen.xoffset) * bytes_per_pixel;
        for (unsigned col = 0; col < w; col++, pixel += bytes_per_pixel)
            memcpy(pixel, &color, bytes_per_pixel);
    }
}

static uint32_t rgb(unsigned red, unsigned green, unsigned blue)
{
    return ((red >> (8 - screen.red.length)) << screen.red.offset)
           | ((green >> (8 - screen.green.length)) << screen.green.offset)
           | ((blue >> (8 - screen.blue.length)) << screen.blue.offset);
}

static void draw(unsigned position, unsigned target)
{
    unsigned width = screen.xres / CELLS;
    unsigned height = screen.yres / 5;
    rectangle(0, 0, screen.xres, screen.yres, rgb(15, 20, 32));
    for (unsigned i = 0; i < CELLS; i++)
        rectangle(i * width + 4, height * 2, width - 8, height, rgb(48, 62, 80));
    rectangle(target * width + width / 4, height * 2, width / 2, height / 3,
              rgb(72, 220, 110));
    rectangle(position * width + width / 4, height * 2 + height / 2,
              width / 2, height / 3, rgb(248, 210, 63));
}

static int keyboard(void)
{
    for (unsigned index = 0; index < 32; index++) {
        char path[40];
        snprintf(path, sizeof path, "/dev/input/event%u", index);
        int fd = open(path, O_RDONLY);
        if (fd < 0)
            continue;
        unsigned char keys[(KEY_MAX + 8) / 8] = {0};
        if (ioctl(fd, EVIOCGBIT(EV_KEY, sizeof keys), keys) >= 0
            && (keys[KEY_A / 8] & (1u << (KEY_A % 8)))
            && (keys[KEY_D / 8] & (1u << (KEY_D % 8))))
            return fd;
        close(fd);
    }
    return -1;
}

int main(int argc, char **argv)
{
    unsigned position = 3, target = 5;
    for (int i = 1; i < argc; i++) {
        unsigned value;
        char extra;
        if (sscanf(argv[i], "start=%u%c", &value, &extra) == 1)
            position = value;
        if (sscanf(argv[i], "target=%u%c", &value, &extra) == 1)
            target = value;
    }
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (position >= CELLS || target >= CELLS || position == target) {
        puts("PILOT_ERROR invalid start or target");
        goto idle;
    }
    if (mount("devtmpfs", "/dev", "devtmpfs", 0, NULL) < 0) {
        perror("PILOT_ERROR devtmpfs");
        goto idle;
    }
    int fb = open("/dev/fb0", O_RDWR);
    if (fb < 0 || ioctl(fb, FBIOGET_VSCREENINFO, &screen) < 0
        || ioctl(fb, FBIOGET_FSCREENINFO, &layout) < 0) {
        perror("PILOT_ERROR framebuffer");
        goto idle;
    }
    bytes_per_pixel = screen.bits_per_pixel / 8;
    if (bytes_per_pixel < 2 || bytes_per_pixel > 4
        || screen.xres < 70 || screen.yres < 50
        || screen.red.length > 8 || screen.green.length > 8 || screen.blue.length > 8) {
        puts("PILOT_ERROR unsupported framebuffer mode");
        goto idle;
    }
    pixels = mmap(NULL, layout.smem_len, PROT_READ | PROT_WRITE, MAP_SHARED, fb, 0);
    if (pixels == MAP_FAILED) {
        perror("PILOT_ERROR mmap");
        goto idle;
    }
    int input = keyboard();
    if (input < 0) {
        puts("PILOT_ERROR keyboard");
        goto idle;
    }
    ioctl(fb, FBIOBLANK, FB_BLANK_UNBLANK);
    printf("PILOT_DISPLAY id=%.16s width=%u height=%u bpp=%u stride=%u\n",
           layout.id, screen.xres, screen.yres, screen.bits_per_pixel, layout.line_length);
    draw(position, target);
    printf("PILOT_READY start=%u target=%u\n", position, target);
    struct input_event event;
    unsigned actions = 0;
    while (read(input, &event, sizeof event) == sizeof event) {
        /* Treat one key-down as one action. Held-key autorepeats are ignored. */
        if (event.type != EV_KEY || event.value != 1
            || (event.code != KEY_A && event.code != KEY_D))
            continue;
        if (event.code == KEY_A && position > 0)
            position--;
        if (event.code == KEY_D && position + 1 < CELLS)
            position++;
        draw(position, target);
        printf("PILOT_ACTION index=%u key=%c position=%u\n", ++actions,
               event.code == KEY_A ? 'a' : 'd', position);
        if (position == target) {
            puts("PILOT_SUCCESS");
            goto idle;
        }
    }
    puts("PILOT_ERROR keyboard read");
idle:
    for (;;)
        pause();
}
