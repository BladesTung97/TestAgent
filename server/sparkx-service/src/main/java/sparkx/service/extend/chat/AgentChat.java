// +----------------------------------------------------------------------
// | SparkX 基于大语言模型和 RAG 的知识库问答系统
// +----------------------------------------------------------------------
// | Copyright (c) 2022~2099 http://ai.sparkshop.cn All rights reserved.
// +----------------------------------------------------------------------
// | Licensed SparkX 并不是自由软件，未经许可不能去掉 SparkX 相关版权
// +----------------------------------------------------------------------
// | Author: NickBai  <1902822973@qq.com>
// +----------------------------------------------------------------------
package sparkx.service.extend.chat;

import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.chat.StreamingChatModel;
import dev.langchain4j.service.TokenStream;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;
import sparkx.service.entity.application.ApplicationEntity;
import sparkx.service.entity.system.ModelsEntity;
import sparkx.service.helper.ApplicationHelper;
import sparkx.service.helper.AssistantBuildHelper;
import sparkx.service.helper.ChatModelBuildHelper;
import sparkx.service.helper.StreamChatModelBuildHelper;
import sparkx.service.mapper.system.ModelsMapper;
import sparkx.service.service.interfaces.application.IAiService;
import sparkx.service.service.interfaces.home.IFileContentService;
import sparkx.service.validate.application.ApplicationChatValidate;

@Slf4j
@Component
public class AgentChat implements IChat {

    @Autowired
    ModelsMapper modelsMapper;

    @Autowired
    AssistantBuildHelper assistantBuildHelper;

    @Autowired
    StreamChatModelBuildHelper streamChatModelBuildHelper;

    @Autowired
    ChatModelBuildHelper chatModelBuildHelper;

    @Autowired
    ApplicationHelper applicationHelper;

    @Autowired
    IFileContentService fileContentService;

    /**
     * 普通模式聊天
     * @param applicationInfo ApplicationEntity
     * @param validate ApplicationSaveValidate
     * @return TokenStream
     */
    @Override
    public TokenStream streamChat(ApplicationEntity applicationInfo, ApplicationChatValidate validate) {

        if (validate.getFileUrl() != null && !validate.getFileUrl().isBlank()) {
            String fileContent = fileContentService.readFileContent(validate.getFileUrl());
            String appendContent = "\n\n[系统提示] 用户上传了附件，文件内容如下：\n" + fileContent;
            validate.setContent(validate.getContent() + appendContent);
        }

        ModelsEntity modelInfo = modelsMapper.selectById(applicationInfo.getModelId());

        validate.setDatasetList(applicationHelper.getRelationDatasetList(validate.getAppId()));
        validate.setToolsList(applicationHelper.getRelationFullToolList(validate.getAppId()));

        StreamingChatModel streamingChatModel = streamChatModelBuildHelper.build(modelInfo, applicationInfo);
        ChatModel chatModel = chatModelBuildHelper.build(modelInfo, applicationInfo);
        IAiService assistant = assistantBuildHelper.build(applicationInfo, validate, streamingChatModel, chatModel);

        TokenStream tokenStream;
        if (applicationInfo.getPrompt().isBlank()) {
            tokenStream = assistant.chatInTokenStream(validate.getContent());
        } else {
            tokenStream = assistant.chatWithSystem(applicationInfo.getPrompt(), validate.getContent());
        }

        return tokenStream;
    }
}