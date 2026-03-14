/**
 * 行业名称映射工具
 * 统一管理行业ID和中文名称的映射关系
 */

// 行业ID到中文名称的映射
export const INDUSTRY_ID_TO_NAME: Record<string, string> = {
  'technology': '科技',
  'military': '军工',
  'energy': '能源',
  'securities': '证券',
  'tourism': '旅游及酒店',
  'banking': '银行',
  'semiconductor': '半导体',
  'battery': '电池',
  'real_estate': '房地产',
  'liquor': '白酒',
  'auto_parts': '汽车零部件',
  'auto_service': '汽车服务',
  'retail': '零售',
  'pharmaceutical': '医药',
  'communication': '通信设备',
  'entertainment': '影视院线',
  'gaming': '游戏',
  'motor': '电机',
  'consumer_electronics': '消费电子',
  'photovoltaic': '光伏设备',
  'insurance': '保险',
  'nonferrous_metals': '有色金属',
  'media': '文化传媒'
};

// 中文名称到行业ID的映射（反向映射）
export const INDUSTRY_NAME_TO_ID: Record<string, string> = {
  '科技': 'technology',
  '军工': 'military',
  '能源': 'energy',
  '证券': 'securities',
  '旅游及酒店': 'tourism',
  '旅游': 'tourism',
  '酒店': 'tourism',
  '银行': 'banking',
  '半导体': 'semiconductor',
  '电池': 'battery',
  '房地产': 'real_estate',
  '白酒': 'liquor',
  '汽车零部件': 'auto_parts',
  '汽车服务': 'auto_service',
  '零售': 'retail',
  '医药': 'pharmaceutical',
  '通信设备': 'communication',
  '影视院线': 'entertainment',
  '游戏': 'gaming',
  '电机': 'motor',
  '消费电子': 'consumer_electronics',
  '光伏设备': 'photovoltaic',
  '保险': 'insurance',
  '有色金属': 'nonferrous_metals',
  '文化传媒': 'media'
};

/**
 * 根据行业ID获取中文名称
 * @param id 行业ID（英文）
 * @returns 行业中文名称，如果未找到则返回ID本身
 */
export function getIndustryName(id: string): string {
  return INDUSTRY_ID_TO_NAME[id] || id;
}

/**
 * 根据中文名称获取行业ID
 * @param name 行业中文名称
 * @returns 行业ID（英文），如果未找到则将名称转换为小写并替换空格为下划线
 */
export function getIndustryId(name: string): string {
  return INDUSTRY_NAME_TO_ID[name] || name.toLowerCase().replace(/\s+/g, '_');
}

/**
 * 验证是否为有效的行业ID
 * @param id 行业ID
 * @returns 是否为有效的行业ID
 */
export function isValidIndustryId(id: string): boolean {
  return id in INDUSTRY_ID_TO_NAME;
}

/**
 * 验证是否为有效的行业名称
 * @param name 行业名称
 * @returns 是否为有效的行业名称
 */
export function isValidIndustryName(name: string): boolean {
  return name in INDUSTRY_NAME_TO_ID;
}

/**
 * 获取所有行业列表
 * @returns 行业列表数组，每项包含id和name
 */
export function getAllIndustries(): Array<{ id: string; name: string }> {
  return Object.entries(INDUSTRY_ID_TO_NAME).map(([id, name]) => ({
    id,
    name
  }));
}

