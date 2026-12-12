#!/usr/bin/python3
"""Debian guest classroom. Run directly with the system GTK3 Python bindings.

The facilitator uses F1 for solo writing, F2 for a static reference, F3 for
an external partner and F4 for mixed practice. Only submitted partner-mode
messages cross the dedicated virtio channel. The complete teaching surface
is visible in this window. This app knows nothing about a neural model.
"""
from collections import deque
import json
import os
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango


PORT = "/dev/virtio-ports/org.nerva.talk"
LIMIT = 240
MODES = ("Waiting", "Solo writing", "Illustrated page", "External AI", "Mixed practice · External AI")
FUNCTIONS = {Gdk.KEY_F1: 1, Gdk.KEY_F2: 2, Gdk.KEY_F3: 3, Gdk.KEY_F4: 4}


class Partner:
    """One outstanding request, bounded FIFO. Connection loss drops pending work."""

    def __init__(self, display, status):
        self.display, self.status = display, status
        self.enabled = False
        self.channel = None
        self.serial = 0
        self.queue = deque()
        self.incoming = bytearray()
        self.outgoing = bytearray()
        self.active = None
        self.retry_at = 0
        self.deadline = 0

    def reset(self):
        if self.channel is not None:
            os.close(self.channel)
            self.channel = None
        self.incoming.clear()
        self.outgoing.clear()
        self.queue.clear()
        self.active = None

    def enable(self, enabled):
        self.reset()
        self.enabled = enabled
        self.retry_at = 0
        if enabled:
            self.poll()

    def submit(self, text):
        if not self.enabled:
            return
        if self.channel is None:
            self.status("Offline · kept here")
            return
        if len(self.queue) >= 12:
            self.status("Queue full · kept here")
            return
        self.serial += 1
        self.queue.append({"id": self.serial, "text": text[:LIMIT]})
        self.poll()

    def packet(self, data):
        self.outgoing.extend(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode())
        self.outgoing.append(10)

    def flush(self):
        if self.outgoing:
            try:
                written = os.write(self.channel, self.outgoing)
            except BlockingIOError:
                return
            if not written:
                raise OSError("disconnected")
            del self.outgoing[:written]

    def receive(self):
        try:
            data = os.read(self.channel, 8192)
        except BlockingIOError:
            return
        if not data:
            raise OSError("disconnected")
        self.incoming.extend(data)
        while b"\n" in self.incoming:
            raw, _, tail = self.incoming.partition(b"\n")
            self.incoming = tail
            if not raw:
                continue
            reply = json.loads(raw.decode("utf-8"))
            if (not isinstance(reply, dict) or set(reply) != {"id", "text"}
                    or type(reply["id"]) is not int or not isinstance(reply["text"], str)):
                raise ValueError("unexpected reply")
            if reply["id"] != self.active:
                continue  # Late or duplicate response, including a previous mode.
            value = reply["text"][:LIMIT]
            if not value.strip() or "\0" in value:
                raise ValueError("invalid text")
            value.encode("utf-8")  # GTK requires well-formed Unicode.
            self.display(value)
            self.packet({"shown": self.active})
            self.active = None
            self.flush()
            self.status("Partner ready")
        if len(self.incoming) > 4096:
            raise ValueError("oversized input")

    def poll(self):
        now = time.monotonic()
        if not self.enabled or now < self.retry_at:
            return True
        try:
            if self.channel is None:
                self.channel = os.open(PORT, os.O_RDWR | os.O_NONBLOCK | os.O_NOCTTY | os.O_CLOEXEC)
                self.status("Partner ready")
            self.receive()
            self.flush()
            if self.active is None and not self.outgoing and self.queue:
                request = self.queue.popleft()
                self.active = request["id"]
                self.deadline = now + 120
                self.packet(request)
                self.flush()
            if self.active is not None:
                if now >= self.deadline:
                    raise TimeoutError("no response")
                self.status("Waiting for reply" + (f" · {len(self.queue)} queued" if self.queue else ""))
        except (OSError, ValueError, RecursionError):
            self.reset()
            self.retry_at = now + 1
            self.status("Partner unavailable")
        return True


STYLE = b"""
window, .paper {background: #f1f5f5;}
.paper, .paper label {font-family: "DejaVu Sans", sans-serif; color: #102b3c; font-size: 19px;}
.header {background: #0e2b3c; border-bottom: 4px solid #ff7b48; padding: 14px 28px;}
.header .brand {color: #ffffff; font-size: 28px; font-weight: bold;}
.header .mode {color: #87ebe0; font-size: 23px; font-weight: bold;}
.card {background: #ffffff; border: 1px solid #cad7db; border-radius: 12px;}
.cardtitle {padding: 14px 20px; border-bottom: 1px solid #d5e0e1;}
.paper .title {font-size: 22px; font-weight: bold;}
.paper .hint {color: #425f70; font-size: 17px;}
.paper .you {color: #006f78; font-size: 17px; font-weight: bold;}
.paper .partner {color: #62428d; font-size: 17px; font-weight: bold;}
.exchange {padding: 11px 16px; border-radius: 9px; background: #e6f5f4;}
.reply {background: #f1ecf8;}
.paper .message {font-size: 28px;}
.paper .symbol {font-size: 92px; font-weight: bold; color: #006f78;}
.paper .number {font-size: 66px; font-weight: bold;}
.paper .marks {font-size: 31px; color: #b3491a;}
.paper .alphabet {font-size: 38px; font-weight: bold; color: #006f78;}
.paper .word {font-size: 23px;}
.paper .greeting {font-size: 35px; font-weight: bold;}
.draft {padding: 14px 18px; border-top: 1px solid #d5e0e1;}
.draft entry {font: 36px "DejaVu Sans Mono"; padding: 8px; border: 2px solid #859fa7;
 background: #ffffff; color: #102b3c; border-radius: 8px; caret-color: #102b3c;}
.draft entry:focus {border-color: #007680;}
.draft button {background: #006b75; border: none; border-radius: 8px; box-shadow: none; padding: 10px 24px;}
.draft button label {font-size: 24px; font-weight: bold; color: #ffffff; text-shadow: none;}
.draft button:hover {background: #004e57;}
.draft button:disabled {background: #607986;}
.draft switch:checked {background: #007680;}
"""


def styled(widget, *styles):
    for name in styles:
        widget.get_style_context().add_class(name)
    return widget


def box(vertical=False, spacing=0, *styles):
    return styled(Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,
                          spacing=spacing), *styles)


def label(value, style, align=0):
    return styled(Gtk.Label(label=value, xalign=align), style)


def add(parent, child, expand=False):
    parent.pack_start(child, expand, True, 0)
    return child


def title(parent, title_text):
    row = add(parent, box(False, 12, "cardtitle"))
    add(row, label(title_text, "title"), True)
    return row


class Classroom:
    def __init__(self, window):
        css = Gtk.CssProvider()
        css.load_from_data(STYLE)
        Gtk.StyleContext.add_provider_for_screen(window.get_screen(), css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.mode = 0
        self.window = window
        self.root = box(True, 0, "paper")
        window.add(self.root)
        header = add(self.root, box(False, 16, "header"))
        add(header, label("NERVA   /   Classroom", "brand"), True)
        self.mode_name = add(header, label(MODES[0], "mode"))
        self.pages = add(self.root, Gtk.Stack(), True)
        self.pages.set_border_width(21)
        welcome = box(True, 18)
        welcome.set_valign(Gtk.Align.CENTER)
        add(welcome, label("Welcome to the classroom", "greeting", .5))
        add(welcome, label("Waiting for the facilitator", "hint", .5))
        self.pages.add_named(welcome, "welcome")
        work = box(False, 20)
        self.pages.add_named(work, "work")

        chat = add(work, box(True, 0, "card"), True)
        heading = title(chat, "Messages")
        self.status = add(heading, label("", "hint", 1))
        self.log = box(True, 10)
        self.log.set_border_width(14)
        scroll = add(chat, Gtk.ScrolledWindow(), True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(self.log)
        scroll.get_vadjustment().connect(
            "changed", lambda a: a.set_value(max(0, a.get_upper()-a.get_page_size())))

        draft = add(chat, box(True, 12, "draft"))
        row = add(draft, box(False, 12))
        self.entry = add(row, Gtk.Entry(), True)
        self.entry.set_width_chars(10)
        self.entry.set_max_length(LIMIT)
        self.entry.set_placeholder_text("Write here")
        self.send = add(row, Gtk.Button(label="Send"))
        self.send.set_sensitive(False)
        switches = add(draft, box(False, 10))
        self.auto = add(switches, Gtk.Switch(active=True))
        add(switches, label("Auto-send every 4 characters", "hint"), True)
        self.length = add(switches, label("0 / 240", "hint", 1))
        self.entry.connect("changed", self.changed)
        self.entry.connect("activate", self.submit)
        self.send.connect("clicked", self.submit)
        self.auto.connect("notify::active", lambda *_: self.focus())

        side = add(work, box(True, 18))
        side.set_size_request(372, -1)
        focus = add(side, box(True, 4, "card"), True)
        title(focus, "Your last message")
        metrics = add(focus, box(False, 12), True)
        metrics.set_homogeneous(True)
        left, right = [add(metrics, box(True, 0), True) for _ in range(2)]
        for col in (left, right):
            col.set_valign(Gtk.Align.CENTER)
        self.letter = add(left, label("–", "symbol", .5))
        self.count = add(right, label("–", "number", .5))
        sizes = Gtk.SizeGroup(mode=Gtk.SizeGroupMode.VERTICAL)
        sizes.add_widget(self.letter)
        sizes.add_widget(self.count)
        add(left, label("Last character", "hint", .5))
        add(right, label("Characters", "hint", .5))
        self.marks = add(focus, label("", "marks", .5))
        self.marks.set_margin_bottom(20)

        self.reference = add(side, box(True, 0, "card"))
        title(self.reference, "Illustrated page")
        table = add(self.reference, Gtk.Grid(column_spacing=16, row_spacing=18))
        table.set_border_width(20)
        table.set_halign(Gtk.Align.CENTER)
        for y, row in enumerate((("A a", "1", "●", "one"), ("D d", "2", "▲ ▲", "two"))):
            for x, word in enumerate(row):
                style = ("alphabet", "alphabet", "marks", "word")[x]
                table.attach(label(word, style, .5), x, y, 1, 1)

        self.link = Partner(lambda value: self.message(value, True), self.set_status)
        self.timer = GLib.timeout_add(50, self.link.poll)
        self.pending_edit = None
        window.connect("key-press-event", self.key)
        window.connect("destroy", self.destroy)

    def destroy(self, *_):
        self.cancel_edit()
        GLib.source_remove(self.timer)
        self.link.enable(False)
        if Gtk.main_level():
            Gtk.main_quit()

    def focus(self):
        self.entry.grab_focus_without_selecting()

    def set_status(self, text):
        if self.status.get_text() != text:
            self.status.set_text(text)

    def key(self, window, event):
        mode = FUNCTIONS.get(event.keyval)
        if not mode:
            return False
        if self.mode != mode:
            self.mode = mode
            self.cancel_edit()
            self.entry.set_text("")
            for child in self.log.get_children():
                child.destroy()
            self.auto.set_active(True)
            self.letter.set_text("–")
            self.count.set_text("–")
            self.marks.set_text("")
            self.mode_name.set_text(MODES[mode])
            self.reference.set_visible(mode != 1)
            self.pages.set_visible_child_name("work")
            self.set_status("No partner")
            self.link.enable(mode in (3, 4))
        self.focus()
        return True

    def cancel_edit(self):
        if self.pending_edit is not None:
            GLib.source_remove(self.pending_edit)
            self.pending_edit = None

    def changed(self, entry):
        length = len(entry.get_text())
        self.send.set_sensitive(bool(length))
        self.length.set_text(f"{length} / {LIMIT}")
        if self.auto.get_active() and length >= 4 and self.pending_edit is None:
            self.pending_edit = GLib.idle_add(self.auto_submit)

    def auto_submit(self):
        self.pending_edit = None
        value = self.entry.get_text()
        if self.auto.get_active() and len(value) >= 4:
            self.entry.set_text(value[4:])
            self.entry.set_position(-1)
            self.message(value[:4])
        return False

    def submit(self, *_):
        self.cancel_edit()
        value = self.entry.get_text()
        if value:
            self.entry.set_text("")
            self.message(value)
        self.focus()

    def message(self, value, partner=False):
        row = add(self.log, box(False, 12, "exchange"))
        if partner:
            styled(row, "reply")
        who = add(row, label("External AI" if partner else "You", "partner" if partner else "you"))
        who.set_size_request(114, -1)
        who.set_valign(Gtk.Align.START)
        who.set_margin_top(6)
        item = add(row, label("", "message"), True)
        item.set_line_wrap(True)
        item.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        attrs = Pango.AttrList()
        attrs.insert(Pango.attr_insert_hyphens_new(False))
        item.set_attributes(attrs)
        item.set_max_width_chars(18)
        item.set_text(value)
        row.show_all()
        if partner:
            return
        self.letter.set_text(value[-1])
        self.count.set_text(str(len(value)))
        # A common length gauge in all conditions. One tick per character.
        self.marks.set_text(" ".join("■" for _ in value[:8]) + (" …" if len(value) > 8 else ""))
        self.link.submit(value)


if __name__ == "__main__":
    window = Gtk.Window(title="NERVA Classroom")
    window.set_default_size(1100, 680)
    classroom = Classroom(window)
    window.maximize()
    window.show_all()
    Gtk.main()
