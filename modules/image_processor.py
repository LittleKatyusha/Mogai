"""
图片处理模块 - 独立的图片优化和转换功能
支持根据配置进行图片优化、格式转换和base64编码
"""
import base64
import io
import logging
from typing import Tuple, Optional
from PIL import Image

logger = logging.getLogger(__name__)


def optimize_image(
    image_data: bytes,
    config: dict,
    original_format: Optional[str] = None
) -> Tuple[bytes, str, Optional[str]]:
    """
    优化图片：压缩、调整尺寸、转换格式等
    
    Args:
        image_data: 原始图片的二进制数据
        config: image_optimization 配置字典
        original_format: 原始图片格式（如'PNG', 'JPEG'等）
        
    Returns:
        (优化后的图片数据, 输出格式, 错误信息)
    """
    try:
        # 打开图片
        img = Image.open(io.BytesIO(image_data))
        original_size = len(image_data)
        
        if original_format is None:
            original_format = img.format or 'PNG'
        
        logger.info(f"[IMG_OPT] 开始优化图片: {img.width}x{img.height}, 格式: {original_format}, 大小: {original_size/1024:.2f}KB")
        
        # 步骤1: 清除元数据
        if config.get('strip_metadata', True):
            logger.debug(f"[IMG_OPT] 清除EXIF元数据")
            img_data = list(img.getdata())
            img_clean = Image.new(img.mode, img.size)
            img_clean.putdata(img_data)
            img = img_clean
        
        # 步骤2: 调整尺寸
        max_w = config.get('max_width', 1920)
        max_h = config.get('max_height', 1080)
        if img.width > max_w or img.height > max_h:
            old_size = (img.width, img.height)
            img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
            logger.info(f"[IMG_OPT] 调整尺寸: {old_size[0]}x{old_size[1]} -> {img.width}x{img.height}")
        
        # 步骤3: 确定输出格式
        output_format = original_format
        if config.get('convert_to_webp', False):
            output_format = 'WEBP'
            logger.debug(f"[IMG_OPT] 转换格式: {original_format} -> WEBP")
        
        # 步骤4: 处理透明度（JPEG不支持透明）
        if output_format in ('JPEG', 'JPG') and img.mode in ('RGBA', 'LA', 'P'):
            logger.debug(f"[IMG_OPT] 转换透明背景为白色（JPEG不支持透明）")
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
            img = background
        
        # 步骤5: 保存优化后的图片
        output = io.BytesIO()
        save_kwargs = {}
        
        # 设置质量参数
        if output_format in ('JPEG', 'JPG'):
            quality = config.get('jpeg_quality', 85)
            save_kwargs['quality'] = quality
            logger.debug(f"[IMG_OPT] JPEG质量: {quality}")
        elif output_format == 'WEBP':
            quality = config.get('webp_quality', 85)
            save_kwargs['quality'] = quality
            logger.debug(f"[IMG_OPT] WEBP质量: {quality}")
        
        # 编码优化
        if config.get('optimize_encoding', True):
            save_kwargs['optimize'] = True
        
        # 渐进式编码
        if output_format == 'WEBP' and config.get('progressive_encoding', False):
            save_kwargs['method'] = 6  # 最慢但压缩率最高
        
        # 保存
        img.save(output, format=output_format, **save_kwargs)
        optimized_data = output.getvalue()
        optimized_size = len(optimized_data)
        
        # 计算压缩率
        reduction = (1 - optimized_size / original_size) * 100 if original_size > 0 else 0
        logger.info(f"[IMG_OPT] 优化完成: {original_size/1024:.2f}KB -> {optimized_size/1024:.2f}KB ({reduction:.1f}% 压缩)")
        
        return optimized_data, output_format, None
        
    except Exception as e:
        error_msg = f"图片优化失败: {type(e).__name__}: {e}"
        logger.error(f"[IMG_OPT] {error_msg}", exc_info=True)
        return None, None, error_msg


def image_to_base64(image_data: bytes, mime_type: str = 'image/png') -> str:
    """
    将图片数据转换为base64 Data URI
    
    Args:
        image_data: 图片的二进制数据
        mime_type: MIME类型（如'image/png', 'image/jpeg'等）
        
    Returns:
        完整的base64 Data URI字符串
    """
    b64_encoded = base64.b64encode(image_data).decode('utf-8')
    data_uri = f"data:{mime_type};base64,{b64_encoded}"
    logger.debug(f"[IMG_BASE64] 转换为base64: {len(image_data)/1024:.2f}KB -> {len(data_uri)} 字符")
    return data_uri


def get_mime_type_from_format(image_format: str) -> str:
    """
    根据图片格式获取MIME类型
    
    Args:
        image_format: 图片格式（如'PNG', 'JPEG', 'WEBP'等）
        
    Returns:
        MIME类型字符串
    """
    format_map = {
        'PNG': 'image/png',
        'JPEG': 'image/jpeg',
        'JPG': 'image/jpeg',
        'WEBP': 'image/webp',
        'GIF': 'image/gif',
        'BMP': 'image/bmp',
        'TIFF': 'image/tiff'
    }
    return format_map.get(image_format.upper(), 'image/png')


def decode_base64_image(base64_data: str) -> Tuple[Optional[bytes], Optional[str], Optional[str]]:
    """
    解码base64图片数据
    
    Args:
        base64_data: base64字符串（可以是纯base64或Data URI格式）
        
    Returns:
        (图片二进制数据, 图片格式, 错误信息)
    """
    try:
        # 处理Data URI格式
        if base64_data.startswith('data:'):
            # 提取MIME类型和base64数据
            if ',' in base64_data:
                header, data = base64_data.split(',', 1)
                mime_type = header.split(';')[0].split(':')[1] if ':' in header else 'image/png'
            else:
                data = base64_data
                mime_type = 'image/png'
        else:
            data = base64_data
            mime_type = 'image/png'
        
        # 解码base64
        image_bytes = base64.b64decode(data)
        
        # 尝试打开图片以验证格式
        img = Image.open(io.BytesIO(image_bytes))
        image_format = img.format or 'PNG'
        
        logger.debug(f"[IMG_DECODE] 解码成功: 格式={image_format}, 大小={len(image_bytes)/1024:.2f}KB")
        
        return image_bytes, image_format, None
        
    except Exception as e:
        error_msg = f"解码base64图片失败: {type(e).__name__}: {e}"
        logger.error(f"[IMG_DECODE] {error_msg}")
        return None, None, error_msg