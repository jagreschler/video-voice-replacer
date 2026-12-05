from video_voice_replacer.sentence_splitter import split_into_sentences
from video_voice_replacer.transcript_word import TranscriptWord


def test_each_sentence_is_its_own_line():
    words = [
        TranscriptWord(start=0.0, end=0.4, text="We've"),
        TranscriptWord(start=0.4, end=0.8, text="got"),
        TranscriptWord(start=0.8, end=1.2, text="a"),
        TranscriptWord(start=1.2, end=1.8, text="sister."),
        TranscriptWord(start=2.0, end=2.3, text="No"),
        TranscriptWord(start=2.3, end=2.7, text="way."),
    ]

    segments = split_into_sentences(words)

    assert len(segments) == 2
    assert segments[0].text == "We've got a sister."
    assert segments[1].text == "No way."


def test_a_line_starts_and_ends_with_its_words():
    words = [
        TranscriptWord(start=1.25, end=1.6, text="See"),
        TranscriptWord(start=1.7, end=2.4, text="that."),
    ]

    segments = split_into_sentences(words)

    assert len(segments) == 1
    line = segments[0]
    assert line.start == 1.25
    assert line.end == 2.4


def test_words_left_over_without_punctuation_become_a_line():
    words = [
        TranscriptWord(start=0.0, end=0.4, text="Done."),
        TranscriptWord(start=0.6, end=0.9, text="Still"),
        TranscriptWord(start=1.0, end=1.4, text="talking"),
    ]

    segments = split_into_sentences(words)

    assert len(segments) == 2
    leftover = segments[1]
    assert leftover.text == "Still talking"
    assert leftover.start == 0.6
    assert leftover.end == 1.4


def test_extra_space_around_a_word_is_trimmed():
    words = [
        TranscriptWord(start=0.0, end=0.4, text=" Hello"),
        TranscriptWord(start=0.5, end=1.0, text=" there. "),
        TranscriptWord(start=1.2, end=1.6, text="Next"),
    ]

    segments = split_into_sentences(words)

    assert len(segments) == 2
    assert segments[0].text == "Hello there."
    assert segments[1].text == "Next"


def test_no_words_gives_no_lines():
    segments = split_into_sentences([])

    assert segments == []


def test_question_and_exclamation_marks_end_sentences():
    words = [
        TranscriptWord(start=0.0, end=0.4, text="What"),
        TranscriptWord(start=0.5, end=1.0, text="the heck?"),
        TranscriptWord(start=1.2, end=1.5, text="No"),
        TranscriptWord(start=1.6, end=2.0, text="way!"),
    ]

    segments = split_into_sentences(words)

    assert len(segments) == 2
    assert segments[0].text == "What the heck?"
    assert segments[1].text == "No way!"


def test_a_closing_quote_does_not_hide_the_ending_mark():
    words = [
        TranscriptWord(start=0.0, end=0.8, text='See that."'),
        TranscriptWord(start=1.0, end=1.4, text="Yes"),
    ]

    segments = split_into_sentences(words)

    assert len(segments) == 2
    assert segments[0].text == 'See that."'
    assert segments[0].end == 0.8
    assert segments[1].text == "Yes"
