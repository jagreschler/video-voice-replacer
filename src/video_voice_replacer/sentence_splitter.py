from video_voice_replacer.transcript_segment import TranscriptSegment


SENTENCE_ENDINGS = ".?!"
TRAILING_QUOTES_AND_SPACES = " \t\n\r\"'“”‘’"


class TranscriptWord:
    def __init__(self, *, start, end, text):
        self.start = start
        self.end = end
        self.text = text


def split_into_sentences(words):
    segments = []
    sentence_words = []
    for word in words:
        sentence_words.append(word)
        if _ends_sentence(word):
            segment = _segment_from_words(sentence_words)
            segments.append(segment)
            sentence_words = []
    if len(sentence_words) > 0:
        segment = _segment_from_words(sentence_words)
        segments.append(segment)
    return segments


def _ends_sentence(word):
    text = word.text.rstrip(TRAILING_QUOTES_AND_SPACES)
    if text == "":
        return False
    last_character = text[-1]
    return last_character in SENTENCE_ENDINGS


def _segment_from_words(words):
    first_word = words[0]
    last_word = words[-1]
    pieces = []
    for word in words:
        piece = word.text.strip()
        if piece == "":
            continue
        pieces.append(piece)
    text = " ".join(pieces)
    text = text.strip()
    segment = TranscriptSegment(
        start=first_word.start,
        end=last_word.end,
        text=text,
    )
    return segment
