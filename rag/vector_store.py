import os

from langchain_chroma import Chroma
from langchain_core.documents import Document

from utils.config_handler import chroma_conf
from model.factory import chat_model, embed_model
from langchain_text_splitters import RecursiveCharacterTextSplitter

from utils.logger_handler import logger
from utils.path_tool import get_abs_path
from utils.file_handler import text_loader, pdf_loader, listdir_with_allowed_type, get_file_md5_hex


class VectorStoreService:
    def __init__(self):
        self.vector_store = Chroma(
            collection_name=chroma_conf["collection_name"],
            embedding_function=embed_model,
            persist_directory=chroma_conf["persist_directory"]
        )

        self.spliter = RecursiveCharacterTextSplitter(
            chunk_size=chroma_conf["chunk_size"],
            chunk_overlap=chroma_conf["chunk_overlap"],
            separators=chroma_conf["separators"],
            length_function=len
        )

    def get_retriever(self):
        return self.vector_store.as_retriever(search_kwargs={"k": chroma_conf["k"]})

    def load_document(self):
        """
        从数据文件夹内读取数据文件，转为向量存入向量库
        需要计算文件的md5去重
        :return:
        """

        def check_mde5(mde5_for_check: str):
            if not os.path.exists(get_abs_path(chroma_conf["md5_hex_store"])):
                # 创建文件
                open(get_abs_path(chroma_conf["md5_hex_store"]), 'w', encoding="utf-8").close()
                logger.error(f"[检查文件md5错误]:{mde5_for_check}不存在")
                return False  # MD5没处理过

            with open(get_abs_path(chroma_conf["md5_hex_store"]), 'r', encoding="utf-8") as f:
                for line in f.readlines():
                    line = line.strip()
                    if line == mde5_for_check:
                        return True  # 处理过

                return False  # 文件没处理过

        def save_md5_hex(mde5_for_check: str):
            with open(get_abs_path(chroma_conf["md5_hex_store"]), 'a', encoding="utf-8") as f:
                f.write(mde5_for_check + "\n")

        def get_file_documents(read_path: str):
            if read_path.endswith("txt"):
                return text_loader(read_path)
            if read_path.endswith("pdf"):
                return pdf_loader(read_path)

            return []

        # 允许的文件名称
        allowed_files_path: list[str] = listdir_with_allowed_type(get_abs_path(chroma_conf["data_path"]),
                                                                  tuple(chroma_conf["allow_knowledge_file_type"]))

        for path in allowed_files_path:
            md5_hex = get_file_md5_hex(path)

            if check_mde5(md5_hex):
                logger.info(f"[检查文件md5错误]:{path}内容已处理过，跳过")
                continue

            try:
                documents: list[Document] = get_file_documents(path)

                if not documents:
                    logger.warning(f"[加载文件错误]:{path}没有内容")
                    continue

                split_document: list[Document] = self.spliter.split_documents(documents)

                if not split_document:
                    logger.warning(f"[加载文件分片后错误]:{path}没有有效内容")
                    continue

                # 将内容存入向量库中
                self.vector_store.add_documents(split_document)

                # 记录已经处理好的md5文件,避免重复处理
                save_md5_hex(md5_hex)
                logger.info(f"[加载文件成功]:{path}内容加载成功")

            except Exception as e:
                # exc_info=True会记录详细的报错堆栈，，如果为False（默认值）仅记录报错信息
                logger.error(f"[加载文件错误]:{path}加载失败，错误信息：{str(e)}", exc_info=True)
                continue


if __name__ == '__main__':
    vs = VectorStoreService()
    vs.load_document()
    retriever = vs.get_retriever()
    res = retriever.invoke("迷路")
    for r in res:
        print(r.page_content)
        print("-" * 20)
