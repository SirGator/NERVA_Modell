"""Track the write, restore and post workflow from validated guest receipts."""

from dataclasses import dataclass

from baby0.vm import require


@dataclass
class NoteWorkflow:
    target: str | None = None
    text: str = ""
    note: str | None = None
    restored: bool = False
    restorations: int = 0
    restored_posts: int = 0
    target_compositions: int = 0
    target_saves: int = 0
    target_restorations: int = 0
    target_posts: int = 0
    target_restored_posts: int = 0

    def target_counts(self):
        return dict(target_compositions=self.target_compositions, target_saves=self.target_saves,
                    target_restorations=self.target_restorations,
                    target_posts=self.target_posts, target_restored_posts=self.target_restored_posts)

    def observe(self, event):
        if "key" in event:
            self.text = (self.text + event["key"])[-48:]
            self.target_compositions += self.text == self.target
            self.restored = False
            return
        if not event.get("used"):
            return

        function = event.get("click")
        if function == "write":
            require(bool(self.text), "guest saved an empty note")
            self.note = self.text
            self.target_saves += self.note == self.target
            self.restored = False
        elif function == "erase":
            require(bool(self.text), "guest erased empty text")
            self.text = self.text[:-1]
            self.target_compositions += self.text == self.target
            self.restored = False
        elif function == "read":
            require(self.note is not None, "guest read without a saved note")
            if self.text != self.note:
                self.text = self.note
                self.restorations += 1
                self.target_restorations += self.text == self.target
                self.restored = True
        elif function == "post":
            require(bool(self.text) and event["post"] == self.text, "posted text differs from receipts")
            self.restored_posts += self.restored
            if self.text == self.target:
                self.target_posts += 1
                self.target_restored_posts += self.restored
            self.text = ""
            self.restored = False
