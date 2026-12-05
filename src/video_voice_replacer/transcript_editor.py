import tkinter as tk

from video_voice_replacer.save_transcript import SaveTranscript
from video_voice_replacer.transcript_segment import TranscriptSegment


class TranscriptEditor:
    def __init__(self, *, segments, output_path, event_bus, root=None):
        self.segments = segments
        self.output_path = str(output_path)
        self.event_bus = event_bus
        self.time_labels = []
        self.text_fields = []
        if root is None:
            self.root = tk.Tk()
        else:
            self.root = root
        self.root.title("Edit transcript")
        self.root.columnconfigure(1, weight=1)
        self._build_rows()
        self._build_save_row()

    def show(self):
        self.root.mainloop()

    def _build_rows(self):
        for index, segment in enumerate(self.segments):
            self._build_row(index, segment)

    def _build_row(self, index, segment):
        time_text = _format_time_range(segment.start, segment.end)
        time_label = tk.Label(self.root, text=time_text)
        time_label.grid(row=index, column=0, sticky="w", padx=8, pady=4)
        text_field = tk.Entry(self.root, width=48)
        text_field.insert(0, segment.text)
        text_field.bind("<KeyRelease>", self._clear_saved_status)
        text_field.grid(row=index, column=1, sticky="ew", padx=8, pady=4)
        self.time_labels.append(time_label)
        self.text_fields.append(text_field)

    def _build_save_row(self):
        row_index = len(self.segments)
        self.save_button = tk.Button(self.root, text="Save", command=self.save)
        self.save_button.grid(row=row_index, column=0, sticky="w", padx=8, pady=8)
        self.status_label = tk.Label(self.root, text="")
        self.status_label.grid(row=row_index, column=1, sticky="w", padx=8, pady=8)

    def save(self):
        edited_segments = _edited_segments(self.segments, self.text_fields)
        command = SaveTranscript(
            output_path=self.output_path,
            segments=edited_segments,
            event_bus=self.event_bus,
        )
        try:
            command.call()
        except OSError as error:
            self.status_label.config(text=f"Could not save: {error}")
            return
        self.status_label.config(text="Saved")

    def _clear_saved_status(self, _event):
        if self.status_label.cget("text") == "Saved":
            self.status_label.config(text="")


def _edited_segments(segments, text_fields):
    edited_segments = []
    for segment, text_field in zip(segments, text_fields):
        edited_text = text_field.get()
        edited_segment = TranscriptSegment(
            start=segment.start,
            end=segment.end,
            text=edited_text,
        )
        edited_segments.append(edited_segment)
    return edited_segments


def _format_time_range(start, end):
    start_label = _format_time(start)
    end_label = _format_time(end)
    return f"{start_label} to {end_label}"


def _format_time(seconds):
    total_tenths = int(round(float(seconds) * 10))
    if total_tenths < 0:
        total_tenths = 0
    minutes = total_tenths // 600
    remainder_tenths = total_tenths % 600
    whole_seconds = remainder_tenths // 10
    tenths = remainder_tenths % 10
    return f"{minutes}:{whole_seconds:02d}.{tenths}"
