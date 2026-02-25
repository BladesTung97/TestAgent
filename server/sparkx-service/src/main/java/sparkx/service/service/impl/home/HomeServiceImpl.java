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

import cn.hutool.core.date.DateUtil;
import cn.hutool.core.util.IdUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;
import sparkx.common.exception.BusinessException;
import sparkx.common.utils.Tool;
import sparkx.service.entity.system.SystemUsersEntity;
import sparkx.service.helper.UserContextHelper;
import sparkx.service.mapper.system.SystemUserMapper;
import sparkx.service.service.interfaces.home.IHomeService;
import sparkx.service.validate.system.PasswordValidate;
import sparkx.service.vo.system.LocalUserVo;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

@Service
public class HomeServiceImpl implements IHomeService {

    // 修改：去掉了默认值的尾部斜杠，避免路径拼接错误
    @Value("${upload.upload-path}")
    private String uploadPath;

    @Autowired
    SystemUserMapper systemUserMapper;

    // 修改：扩展允许上传的文件类型，包含文档和压缩包等
    private static final Set<String> ALLOWED_EXTENSIONS = new HashSet<>(
            Arrays.asList(
                    "png", "jpg", "jpeg", "gif", "webp", "svg",
                    "pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx",
                    "txt", "md", "csv", "json", "xml", "zip", "rar"
            )
    );

    /**
     * 上传文件 (原名为 uploadImage，现已兼容所有文件类型)
     * @param file MultipartFile
     * @return String
     */
    @Override
    public String uploadImage(MultipartFile file) {

        if (file.isEmpty()) {
            throw new BusinessException("文件不能为空");
        }

        // 获取文件名并提取后缀
        String originalFilename = file.getOriginalFilename();
        if (originalFilename == null || !originalFilename.contains(".")) {
            throw new BusinessException("文件名无效");
        }

        String fileExtension = originalFilename.substring(originalFilename.lastIndexOf(".") + 1).toLowerCase();

        // 校验文件后缀
        if (!ALLOWED_EXTENSIONS.contains(fileExtension)) {
            throw new BusinessException("不支持的文件类型: " + fileExtension);
        }

        try {
            // 修改：使用系统无关的分隔符 File.separator
            // 存储路径结构: upload-path/files/20230101/uuid.ext
            String datePath = DateUtil.today().replace("-", "");
            String relativeDir = "files" + File.separator + datePath + File.separator;
            String savePathStr = uploadPath + File.separator + relativeDir;

            Path directoryPath = Paths.get(savePathStr);
            if (!Files.exists(directoryPath)) {
                Files.createDirectories(directoryPath);
            }

            String newFileName = IdUtil.fastSimpleUUID() + "." + fileExtension;
            Path targetLocation = directoryPath.resolve(newFileName);
            Files.copy(file.getInputStream(), targetLocation);

            // 返回给前端的URL路径 (统一使用正斜杠 /，因为这是Web URL)
            return "/" + relativeDir.replace(File.separator, "/") + newFileName;

        } catch (IOException ex) {
            // 打印错误堆栈，方便调试
            ex.printStackTrace();
            throw new BusinessException("上传文件失败: " + ex.getMessage());
        }
    }

    /**
     * 更改密码
     * @param validate PasswordValidate
     */
    @Override
    public void changePassword(PasswordValidate validate) {

        LocalUserVo userData = UserContextHelper.getUser();
        SystemUsersEntity userInfo = systemUserMapper.selectById(userData.getUserId());

        // 对比密码
        if (!Tool.verifyPassword(userInfo.getPassword(), validate.getOldPwd(), userInfo.getSalt())) {
            throw new BusinessException("旧密码错误");
        }

        userInfo.setPassword(Tool.makePassword(validate.getNewPwd(), userInfo.getSalt()));
        userInfo.setUpdateTime(Tool.nowDateTime());
        systemUserMapper.updateById(userInfo);
    }
}