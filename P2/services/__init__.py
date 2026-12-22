from .color import Color
from .ffmpeg_utils import FFmpegUtils
from .metrics import ImageMetrics
from .jpeg.codec import MiniJPEGCodec
from .wavelets import dwt_codec

class pec(Color, FFmpegUtils, ImageMetrics, MiniJPEGCodec):
    pass

