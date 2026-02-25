// +----------------------------------------------------------------------
// | SparkX 基于大语言模型和 RAG 的知识库问答系统
// +----------------------------------------------------------------------
// | Copyright (c) 2022~2099 http://ai.sparkshop.cn All rights reserved.
// +----------------------------------------------------------------------
// | Licensed SparkX 并不是自由软件，未经许可不能去掉 SparkX 相关版权
// +----------------------------------------------------------------------
// | Author: NickBai  <1902822973@qq.com>
// +----------------------------------------------------------------------
package sparkx.service.service.impl.home;

import cn.hutool.core.io.FileUtil;
import cn.hutool.poi.excel.ExcelReader;
import cn.hutool.poi.excel.ExcelUtil;
import dev.langchain4j.data.document.Document;
import dev.langchain4j.data.document.DocumentParser;
import dev.langchain4j.data.document.parser.apache.pdfbox.ApachePdfBoxDocumentParser;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import sparkx.common.exception.BusinessException;
import sparkx.service.service.interfaces.home.IFileContentService;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;

@Service
public class FileContentServiceImpl implements IFileContentService {

    @Value("${upload.upload-path}")
    private String uploadPath;

    @Override
    public String readFileContent(String fileUrl) {
        if (fileUrl == null || fileUrl.isBlank()) {
            return "";
        }

        try {
            String localPath = fileUrl;
            if (fileUrl.startsWith("/files/")) {
                localPath = uploadPath + fileUrl;
            } else if (fileUrl.startsWith("http")) {
                String pathAfterFiles = fileUrl.substring(fileUrl.indexOf("/files/") + 7);
                localPath = uploadPath + "/files/" + pathAfterFiles;
            }

            File file = new File(localPath);
            if (!file.exists()) {
                return "[系统提示: 文件不存在]";
            }

            String fileName = file.getName().toLowerCase();
            String extension = fileName.substring(fileName.lastIndexOf(".") + 1);

            return switch (extension) {
                case "pdf" -> parsePdf(file);
                case "docx" -> parseDocx(file);
                case "doc" -> parseDoc(file);
                case "xlsx", "xls" -> parseExcel(file);
                case "txt", "md", "csv", "json", "xml" -> parseText(file);
                default -> "[系统提示: 不支持的文件类型: " + extension + "]";
            };
        } catch (Exception e) {
            e.printStackTrace();
            return "[系统提示: 读取文件失败: " + e.getMessage() + "]";
        }
    }

    private String parsePdf(File file) {
        try {
            byte[] bytes = FileUtil.readBytes(file);
            InputStream inputStream = new ByteArrayInputStream(bytes);
            DocumentParser parser = new ApachePdfBoxDocumentParser();
            Document document = parser.parse(inputStream);
            return document.text();
        } catch (Exception e) {
            e.printStackTrace();
            return "[系统提示: PDF解析失败: " + e.getMessage() + "]";
        }
    }

    private String parseDocx(File file) {
        try {
            return "[系统提示: DOCX文件需要Apache POI库支持，暂不支持直接读取，建议转换为PDF格式]";
        } catch (Exception e) {
            e.printStackTrace();
            return "[系统提示: DOCX解析失败: " + e.getMessage() + "]";
        }
    }

    private String parseDoc(File file) {
        try {
            return "[系统提示: DOC文件需要Apache POI库支持，暂不支持直接读取，建议转换为PDF格式]";
        } catch (Exception e) {
            e.printStackTrace();
            return "[系统提示: DOC解析失败: " + e.getMessage() + "]";
        }
    }

    private String parseExcel(File file) {
        try {
            ExcelReader reader = ExcelUtil.getReader(file);
            List<List<Object>> data = reader.read();
            StringBuilder sb = new StringBuilder();
            for (List<Object> row : data) {
                for (Object cell : row) {
                    if (cell != null) {
                        sb.append(cell.toString()).append("\t");
                    }
                }
                sb.append("\n");
            }
            return sb.toString();
        } catch (Exception e) {
            e.printStackTrace();
            return "[系统提示: Excel解析失败: " + e.getMessage() + "]";
        }
    }

    private String parseText(File file) {
        try {
            return FileUtil.readString(file, StandardCharsets.UTF_8);
        } catch (Exception e) {
            e.printStackTrace();
            return "[系统提示: 文本文件读取失败: " + e.getMessage() + "]";
        }
    }
}
