<template>
  <div class="settings-page">
    <div class="settings-header">
      <h1 class="page-title">系统设置</h1>
      <p class="page-subtitle">配置网络代理、Cloudflare 绕过服务与下载偏好设置。保存后即时生效，无需重启服务。</p>
    </div>

    <div v-if="loading" class="loading-state">
      <el-skeleton :rows="8" animated />
    </div>

    <div v-else class="settings-content">
      <el-form :model="form" label-position="top" class="settings-form">
        <!-- 代理设置卡片 -->
        <div class="settings-card">
          <div class="card-header">
            <div class="card-title">
              <el-icon><Connection /></el-icon>
              <span>代理服务配置</span>
            </div>
            <el-tag size="small" :type="form.USE_PROXY ? 'success' : 'info'">
              {{ form.USE_PROXY ? '代理已启用' : '代理未启用' }}
            </el-tag>
          </div>

          <div class="card-body">
            <el-form-item label="启用全局代理">
              <div class="switch-row">
                <el-switch v-model="form.USE_PROXY" active-text="开启" inactive-text="关闭" />
                <span class="hint-text">境内网络访问 Hanime 资源必须开启代理</span>
              </div>
            </el-form-item>

            <el-form-item label="代理服务器地址" v-if="form.USE_PROXY">
              <div class="input-with-action">
                <el-input
                  v-model="form.PROXY_URL"
                  placeholder="例如: http://192.168.1.2:7893 或 http://user:pass@127.0.0.1:7890"
                  clearable
                />
                <el-button
                  type="primary"
                  plain
                  :loading="testingProxy"
                  @click="handleTestProxy"
                >
                  测试连通性
                </el-button>
              </div>
              <div v-if="proxyTestResult" class="test-feedback" :class="{ success: proxyTestResult.success, error: !proxyTestResult.success }">
                <el-icon><component :is="proxyTestResult.success ? 'CircleCheck' : 'CircleClose'" /></el-icon>
                <span>{{ proxyTestResult.message }}</span>
              </div>
            </el-form-item>

            <el-divider />

            <el-form-item label="视频下载走代理">
              <div class="switch-row">
                <el-switch v-model="form.USE_DOWNLOAD_PROXY" active-text="走代理" inactive-text="直连下载" />
                <span class="hint-text">视频源文件一般支持直连且速度更快，仅在直连经常下载失败时建议开启</span>
              </div>
            </el-form-item>

            <el-form-item label="下载专用代理地址" v-if="form.USE_DOWNLOAD_PROXY">
              <el-input
                v-model="form.DOWNLOAD_PROXY_URL"
                placeholder="留空则复用上方全局代理地址"
                clearable
              />
            </el-form-item>
          </div>
        </div>

        <!-- Cloudflare Bypass 与保活卡片 -->
        <div class="settings-card">
          <div class="card-header">
            <div class="card-title">
              <el-icon><Lock /></el-icon>
              <span>Cloudflare 绕过与保活</span>
            </div>
            <el-tag size="small" :type="form.CLOUDFLARE_BYPASS_SERVICE_URL ? 'success' : 'warning'">
              {{ form.CLOUDFLARE_BYPASS_SERVICE_URL ? '服务已配置' : '未配置服务' }}
            </el-tag>
          </div>

          <div class="card-body">
            <el-form-item label="Bypass 服务地址">
              <div class="input-with-action">
                <el-input
                  v-model="form.CLOUDFLARE_BYPASS_SERVICE_URL"
                  placeholder="例如: http://192.168.1.10:7789"
                  clearable
                />
                <el-button
                  type="primary"
                  plain
                  :loading="testingCF"
                  @click="handleTestCF"
                >
                  测试并预热
                </el-button>
              </div>
              <div v-if="cfTestResult" class="test-feedback" :class="{ success: cfTestResult.success, error: !cfTestResult.success }">
                <el-icon><component :is="cfTestResult.success ? 'CircleCheck' : 'CircleClose'" /></el-icon>
                <span>{{ cfTestResult.message }}</span>
              </div>
            </el-form-item>

            <el-divider />

            <el-form-item label="启用后台定时保活">
              <div class="switch-row">
                <el-switch v-model="form.ENABLE_CF_KEEPALIVE" active-text="开启保活" inactive-text="关闭保活" />
                <span class="hint-text">后台定时向源站探活保持 Cookie 活跃，避免每次访问时出现 5 秒等待</span>
              </div>
            </el-form-item>

            <el-form-item label="保活探活周期" v-if="form.ENABLE_CF_KEEPALIVE">
              <el-select v-model="form.CF_KEEPALIVE_INTERVAL" style="width: 260px;">
                <el-option :value="300" label="5 分钟 (300 秒)" />
                <el-option :value="600" label="10 分钟 (600 秒 - 推荐)" />
                <el-option :value="900" label="15 分钟 (900 秒)" />
                <el-option :value="1800" label="30 分钟 (1800 秒)" />
              </el-select>
            </el-form-item>
          </div>
        </div>

        <!-- 视频下载与任务配置卡片 -->
        <div class="settings-card">
          <div class="card-header">
            <div class="card-title">
              <el-icon><Download /></el-icon>
              <span>下载偏好设置</span>
            </div>
            <el-tag size="small" type="primary">
              并发上限: {{ form.MAX_CONCURRENT_DOWNLOADS }} 任务
            </el-tag>
          </div>

          <div class="card-body">
            <el-form-item label="默认下载分辨率">
              <div class="radio-row">
                <el-radio-group v-model="form.DEFAULT_DOWNLOAD_RESOLUTION">
                  <el-radio-button label="1080p">1080p 超清 (默认)</el-radio-button>
                  <el-radio-button label="720p">720p 高清</el-radio-button>
                  <el-radio-button label="480p">480p 标清</el-radio-button>
                </el-radio-group>
                <span class="hint-text">若部分作品仅提供较低分辨率（如仅有 720p），将自动智能降级适配</span>
              </div>
            </el-form-item>

            <el-divider />

            <el-form-item label="按系列自动创建分组">
              <div class="switch-row">
                <el-switch v-model="form.AUTO_GROUP_BY_SERIES" active-text="开启自动归档" inactive-text="保存在根目录" />
                <span class="hint-text">开启后将按官方系列名称自动归纳至子文件夹；独立单集作品不进行分组</span>
              </div>
            </el-form-item>

            <el-divider />

            <div class="two-col-grid">
              <el-form-item label="同时下载数量">
                <el-input-number
                  v-model="form.MAX_CONCURRENT_DOWNLOADS"
                  :min="1"
                  :max="10"
                  :step="1"
                  style="width: 160px;"
                />
                <div class="hint-text">超出并发限制的任务将自动排队，空闲后自动开始</div>
              </el-form-item>

              <el-form-item label="下载速度限制">
                <div class="speed-limit-row">
                  <el-input-number
                    v-model="form.DOWNLOAD_SPEED_LIMIT"
                    :min="0"
                    :step="500"
                    style="width: 160px;"
                  />
                  <span class="unit-text">KB/s</span>
                </div>
                <div class="hint-text">0 表示不限速</div>
              </el-form-item>
            </div>
          </div>
        </div>

        <!-- 基础配置卡片 -->
        <div class="settings-card">
          <div class="card-header">
            <div class="card-title">
              <el-icon><Folder /></el-icon>
              <span>基础设置</span>
            </div>
          </div>

          <div class="card-body">
            <div class="two-col-grid">
              <el-form-item label="源站基础地址">
                <el-input v-model="form.HANIME_BASE_URL" placeholder="https://hanime1.me" />
              </el-form-item>

              <el-form-item label="日志等级">
                <el-select v-model="form.LOG_LEVEL" style="width: 140px;">
                  <el-option value="DEBUG" label="DEBUG" />
                  <el-option value="INFO" label="INFO" />
                  <el-option value="WARNING" label="WARNING" />
                  <el-option value="ERROR" label="ERROR" />
                </el-select>
              </el-form-item>
            </div>
          </div>
        </div>

        <!-- 保存按钮操作条 -->
        <div class="actions-bar">
          <el-button size="large" @click="fetchSettings" :disabled="saving">
            <el-icon><RefreshRight /></el-icon> 重新拉取
          </el-button>
          <el-button type="primary" size="large" :loading="saving" @click="handleSave">
            <el-icon><Check /></el-icon> 保存并热重载配置
          </el-button>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, reactive, onMounted } from 'vue';
import { ElMessage } from 'element-plus';
import {
  Connection,
  Lock,
  Folder,
  Check,
  RefreshRight,
  CircleCheck,
  CircleClose,
  Download
} from '@element-plus/icons-vue';
import { SettingsApi, SettingsData, TestResult } from '../api/settings';

export default defineComponent({
  name: 'Settings',
  components: {
    Connection,
    Lock,
    Folder,
    Check,
    RefreshRight,
    CircleCheck,
    CircleClose,
    Download
  },
  setup() {
    const loading = ref(true);
    const saving = ref(false);
    const testingProxy = ref(false);
    const testingCF = ref(false);

    const proxyTestResult = ref<TestResult | null>(null);
    const cfTestResult = ref<TestResult | null>(null);

    const form = reactive<SettingsData>({
      USE_PROXY: true,
      PROXY_URL: '',
      USE_DOWNLOAD_PROXY: false,
      DOWNLOAD_PROXY_URL: '',
      CLOUDFLARE_BYPASS_SERVICE_URL: '',
      ENABLE_CF_KEEPALIVE: true,
      CF_KEEPALIVE_INTERVAL: 600,
      HANIME_BASE_URL: 'https://hanime1.me',
      DOWNLOAD_PATH: '',
      DB_PATH: '',
      LOG_LEVEL: 'INFO',
      MAX_CONCURRENT_DOWNLOADS: 3,
      DOWNLOAD_SPEED_LIMIT: 0,
      AUTO_GROUP_BY_SERIES: true,
      DEFAULT_DOWNLOAD_RESOLUTION: '1080p'
    });

    const fetchSettings = async () => {
      loading.value = true;
      proxyTestResult.value = null;
      cfTestResult.value = null;
      try {
        const data = await SettingsApi.getSettings();
        Object.assign(form, data);
      } catch (err: any) {
        ElMessage.error('获取系统设置失败: ' + (err.message || '网络异常'));
      } finally {
        loading.value = false;
      }
    };

    const handleSave = async () => {
      saving.value = true;
      try {
        const res = await SettingsApi.updateSettings({
          USE_PROXY: form.USE_PROXY,
          PROXY_URL: form.PROXY_URL,
          USE_DOWNLOAD_PROXY: form.USE_DOWNLOAD_PROXY,
          DOWNLOAD_PROXY_URL: form.DOWNLOAD_PROXY_URL,
          CLOUDFLARE_BYPASS_SERVICE_URL: form.CLOUDFLARE_BYPASS_SERVICE_URL,
          ENABLE_CF_KEEPALIVE: form.ENABLE_CF_KEEPALIVE,
          CF_KEEPALIVE_INTERVAL: form.CF_KEEPALIVE_INTERVAL,
          HANIME_BASE_URL: form.HANIME_BASE_URL,
          LOG_LEVEL: form.LOG_LEVEL,
          MAX_CONCURRENT_DOWNLOADS: form.MAX_CONCURRENT_DOWNLOADS,
          DOWNLOAD_SPEED_LIMIT: form.DOWNLOAD_SPEED_LIMIT,
          AUTO_GROUP_BY_SERIES: form.AUTO_GROUP_BY_SERIES,
          DEFAULT_DOWNLOAD_RESOLUTION: form.DEFAULT_DOWNLOAD_RESOLUTION
        });
        if (res.success) {
          ElMessage.success(res.message || '配置更新成功并已即时热加载！');
          if (res.settings) {
            Object.assign(form, res.settings);
          }
        }
      } catch (err: any) {
        ElMessage.error('保存失败: ' + (err.message || '未知错误'));
      } finally {
        saving.value = false;
      }
    };

    const handleTestProxy = async () => {
      if (!form.PROXY_URL) {
        ElMessage.warning('请先输入代理地址');
        return;
      }
      testingProxy.value = true;
      proxyTestResult.value = null;
      try {
        const res = await SettingsApi.testProxy(form.PROXY_URL);
        proxyTestResult.value = res;
      } catch (err: any) {
        proxyTestResult.value = {
          success: false,
          message: '测试异常: ' + (err.message || '连接超时')
        };
      } finally {
        testingProxy.value = false;
      }
    };

    const handleTestCF = async () => {
      if (!form.CLOUDFLARE_BYPASS_SERVICE_URL) {
        ElMessage.warning('请先输入 CF Bypass 服务地址');
        return;
      }
      testingCF.value = true;
      cfTestResult.value = null;
      try {
        const res = await SettingsApi.testCF(form.CLOUDFLARE_BYPASS_SERVICE_URL, form.USE_PROXY ? form.PROXY_URL : '');
        cfTestResult.value = res;
      } catch (err: any) {
        cfTestResult.value = {
          success: false,
          message: '测试异常: ' + (err.message || '连接超时')
        };
      } finally {
        testingCF.value = false;
      }
    };

    onMounted(() => {
      fetchSettings();
    });

    return {
      loading,
      saving,
      testingProxy,
      testingCF,
      proxyTestResult,
      cfTestResult,
      form,
      fetchSettings,
      handleSave,
      handleTestProxy,
      handleTestCF
    };
  }
});
</script>

<style scoped>
.settings-page {
  max-width: 900px;
  margin: 0 auto;
  padding: 20px 16px 60px;
}

.settings-header {
  margin-bottom: 24px;
}

.page-title {
  font-size: 26px;
  font-weight: 700;
  color: var(--text-color, #fff);
  margin-bottom: 8px;
}

.page-subtitle {
  font-size: 14px;
  color: var(--text-secondary-color, #8e8e93);
  line-height: 1.5;
}

.settings-card {
  background-color: var(--bg-secondary-color, #1e1e20);
  border: 1px solid var(--border-color, rgba(255, 255, 255, 0.1));
  border-radius: 12px;
  margin-bottom: 24px;
  overflow: hidden;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-color, rgba(255, 255, 255, 0.08));
  background-color: rgba(255, 255, 255, 0.02);
}

.card-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-color, #fff);
}

.card-title .el-icon {
  font-size: 18px;
  color: var(--primary-color, #fc4c02);
}

.card-body {
  padding: 20px;
}

.switch-row {
  display: flex;
  align-items: center;
  gap: 16px;
}

.hint-text {
  font-size: 13px;
  color: var(--text-secondary-color, #8e8e93);
}

.input-with-action {
  display: flex;
  gap: 12px;
  width: 100%;
}

.field-tip {
  font-size: 12px;
  color: var(--text-secondary-color, #8e8e93);
  margin-top: 6px;
  line-height: 1.5;
}

.field-tip code {
  background: rgba(255, 255, 255, 0.08);
  padding: 2px 6px;
  border-radius: 4px;
}

.test-feedback {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  font-size: 13px;
  padding: 8px 12px;
  border-radius: 6px;
}

.test-feedback.success {
  background-color: rgba(103, 194, 58, 0.12);
  color: #67c23a;
  border: 1px solid rgba(103, 194, 58, 0.25);
}

.test-feedback.error {
  background-color: rgba(245, 108, 108, 0.12);
  color: #f56c6c;
  border: 1px solid rgba(245, 108, 108, 0.25);
}

.actions-bar {
  display: flex;
  justify-content: flex-end;
  gap: 16px;
  margin-top: 30px;
}

.two-col-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 20px;
}

.radio-row {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.speed-limit-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.unit-text {
  font-size: 14px;
  color: var(--text-secondary-color, #8e8e93);
}
</style>
