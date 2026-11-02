import request from '../utils/request';

export interface SettingsData {
  USE_PROXY: boolean;
  PROXY_URL: string;
  USE_DOWNLOAD_PROXY: boolean;
  DOWNLOAD_PROXY_URL: string;
  CLOUDFLARE_BYPASS_SERVICE_URL: string;
  ENABLE_CF_KEEPALIVE: boolean;
  CF_KEEPALIVE_INTERVAL: number;
  HANIME_BASE_URL: string;
  DOWNLOAD_PATH: string;
  DB_PATH: string;
  LOG_LEVEL: string;
  MAX_CONCURRENT_DOWNLOADS: number;
  DOWNLOAD_SPEED_LIMIT: number;
  AUTO_GROUP_BY_SERIES: boolean;
  DEFAULT_DOWNLOAD_RESOLUTION: string;
}

export interface TestResult {
  success: boolean;
  message: string;
  latency_ms?: number;
}

export const SettingsApi = {
  /**
   * 获取当前设置
   */
  getSettings: async (): Promise<SettingsData> => {
    const response = await request.get<SettingsData>('/settings');
    return response.data;
  },

  /**
   * 更新设置并触发热重载
   */
  updateSettings: async (data: Partial<SettingsData>): Promise<{ success: boolean; message: string; settings: SettingsData }> => {
    const response = await request.post('/settings', data);
    return response.data;
  },

  /**
   * 测试代理连接
   */
  testProxy: async (proxy_url?: string): Promise<TestResult> => {
    const response = await request.post<TestResult>('/settings/test-proxy', { proxy_url });
    return response.data;
  },

  /**
   * 测试 CF Bypass 服务连通性
   */
  testCF: async (service_url?: string, proxy_url?: string): Promise<TestResult> => {
    const response = await request.post<TestResult>('/settings/test-cf', { service_url, proxy_url });
    return response.data;
  }
};
