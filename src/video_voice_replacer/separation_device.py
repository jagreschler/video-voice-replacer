class SeparationDevice:
    def call(self):
        import torch

        mps_backend = torch.backends.mps
        mps_available = mps_backend.is_available()
        if mps_available:
            return "mps"
        return "cpu"
