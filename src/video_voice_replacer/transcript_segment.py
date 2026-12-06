BLANK_TRANSCRIPT_MESSAGE = "Every line is blank, so there is nothing to speak."


class TranscriptSegment:
    def __init__(self, *, start, end, text):
        self.start = start
        self.end = end
        self.text = text


def segment_text_is_blank(segment):
    stripped = segment.text.strip()
    blank = stripped == ""
    return blank


def every_segment_is_blank(segments):
    for segment in segments:
        blank = segment_text_is_blank(segment)
        if not blank:
            return False
    return True
