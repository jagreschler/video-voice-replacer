from video_voice_replacer.transcript_segment import segment_text_is_blank

DOLLARS_PER_MILLION_CHARACTERS = 15


class SpeechCost:
    def __init__(self, *, character_count, estimated_dollars):
        self.character_count = character_count
        self.estimated_dollars = estimated_dollars


def estimate_speech_cost(segments):
    character_count = 0
    for segment in segments:
        if segment_text_is_blank(segment):
            continue
        character_count = character_count + len(segment.text)
    cost = estimate_character_cost(character_count)
    return cost


def estimate_character_cost(character_count):
    estimated_dollars = character_count * DOLLARS_PER_MILLION_CHARACTERS / 1_000_000
    cost = SpeechCost(
        character_count=character_count,
        estimated_dollars=estimated_dollars,
    )
    return cost
