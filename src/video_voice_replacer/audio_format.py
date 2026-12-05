class AudioFormat:
    def __init__(self, *, sample_rate, channel_layout):
        self.sample_rate = sample_rate
        self.channel_layout = channel_layout
