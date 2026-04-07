import os, hashlib
from utils.logger_handler import logger
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader


def get_file_md5_hex(file_path: str):
    """
    获取文件的md5的16进制字符串
    :return:
    """
    if not os.path.exists(file_path):
        logger.error(f"[md5计算]，文件{file_path}不存在")
        return

    if not os.path.isfile(file_path):
        logger.error(f"[md5计算]，路径{file_path}不是文件")
        return

    md5_obj = hashlib.md5()

    chunk_size = 4096  # 4KB分片
    try:
        with open(file_path, "rb") as f:  # 二进制打开
            while chunk := f.read(chunk_size):
                md5_obj.update(chunk)

            md5_hex = md5_obj.hexdigest()
            return md5_hex
    except Exception as e:
        logger.error(f"[md5计算]，文件{file_path}计算失败，错误信息：{str(e)}")
        return None


def listdir_with_allowed_type(path: str, allowed_types: tuple[str]):
    """
    返回文件夹中的文件列表(允许后缀的文件)
    :return:
    """
    files = []
    if not os.path.exists(path):
        logger.error(f"[获取允许的文件类型错误]:{path}不是有效文件夹")
        return allowed_types

    for f in os.listdir(path):
        if f.endswith(allowed_types):
            files.append(os.path.join(path, f))

    return tuple(files)


def pdf_loader(file_path: str, password: str = None) -> list[Document]:
    return PyPDFLoader(file_path, password).load()


def text_loader(file_path: str) -> list[Document]:
    return TextLoader(file_path,encoding="utf-8").load()
