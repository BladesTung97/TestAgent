import config from "@/config"
import http from "@/utils/request"

export default {
    upload: {
        url: '/api/index/upload',
        name: "文件上传",
        post: async function(data){
            return await http.post(this.url, data, {
                headers: {
                    'Content-Type': 'multipart/form-data'
                }
            });
        }
    }
}