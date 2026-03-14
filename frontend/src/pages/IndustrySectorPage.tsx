import React from 'react';
import { motion } from 'framer-motion';

interface IndustrySectorPageProps {
  onSectorSelect?: (sectorId: string, sectorName: string) => void;
}

interface SectorData {
  id: string;
  name: string;
  icon: string;
  description: string;
  stocks?: Array<{
    code: string;
    name: string;
    price?: number;
    change?: number;
    changePercent?: number;
  }>;
}

const IndustrySectorPage: React.FC<IndustrySectorPageProps> = ({
  onSectorSelect,
}) => {

  // 行业板块数据配置
  const sectorConfigs: SectorData[] = [
    {
      id: 'technology',
      name: '科技',
      icon: '💻',
      description: '科技创新类股票推荐',
      stocks: [
        { code: '000001', name: '平安银行', price: 12.50, change: 0.15, changePercent: 1.22 },
        { code: '000002', name: '万科A', price: 18.80, change: -0.30, changePercent: -1.57 },
        { code: '000858', name: '五粮液', price: 156.80, change: 2.40, changePercent: 1.55 },
      ]
    },
    {
      id: 'military',
      name: '军工',
      icon: '🚀',
      description: '军工国防类股票推荐',
      stocks: [
        { code: '002415', name: '海康威视', price: 45.20, change: 0.80, changePercent: 1.80 },
        { code: '600893', name: '航发动力', price: 23.60, change: -0.40, changePercent: -1.67 },
      ]
    },
    {
      id: 'energy',
      name: '能源',
      icon: '⚡',
      description: '能源类股票推荐',
      stocks: [
        { code: '600519', name: '贵州茅台', price: 1680.00, change: 25.00, changePercent: 1.51 },
        { code: '000858', name: '五粮液', price: 156.80, change: 2.40, changePercent: 1.55 },
      ]
    },
    {
      id: 'securities',
      name: '证券',
      icon: '📊',
      description: '证券金融类股票推荐',
      stocks: [
        { code: '000001', name: '平安银行', price: 12.50, change: 0.15, changePercent: 1.22 },
        { code: '600036', name: '招商银行', price: 38.90, change: 0.60, changePercent: 1.57 },
      ]
    },
    {
      id: 'tourism',
      name: '旅游及酒店',
      icon: '🏨',
      description: '旅游酒店类股票推荐',
      stocks: [
        { code: '000069', name: '华侨城A', price: 6.80, change: 0.10, changePercent: 1.49 },
        { code: '600754', name: '锦江酒店', price: 28.50, change: -0.50, changePercent: -1.72 },
      ]
    },
    {
      id: 'banking',
      name: '银行',
      icon: '🏦',
      description: '银行类股票推荐',
      stocks: [
        { code: '000001', name: '平安银行', price: 12.50, change: 0.15, changePercent: 1.22 },
        { code: '600036', name: '招商银行', price: 38.90, change: 0.60, changePercent: 1.57 },
        { code: '601398', name: '工商银行', price: 5.20, change: 0.05, changePercent: 0.97 },
      ]
    },
    {
      id: 'semiconductor',
      name: '半导体',
      icon: '🔬',
      description: '半导体类股票推荐',
      stocks: [
        { code: '002415', name: '海康威视', price: 45.20, change: 0.80, changePercent: 1.80 },
        { code: '688981', name: '中芯国际', price: 52.30, change: -1.20, changePercent: -2.24 },
      ]
    },
    {
      id: 'battery',
      name: '电池',
      icon: '🔋',
      description: '电池类股票推荐',
      stocks: [
        { code: '300750', name: '宁德时代', price: 380.50, change: 8.50, changePercent: 2.29 },
        { code: '002594', name: '比亚迪', price: 245.80, change: 5.20, changePercent: 2.16 },
      ]
    },
    {
      id: 'real_estate',
      name: '房地产',
      icon: '🏠',
      description: '房地产类股票推荐',
      stocks: [
        { code: '000002', name: '万科A', price: 18.80, change: -0.30, changePercent: -1.57 },
        { code: '001979', name: '招商蛇口', price: 12.60, change: 0.20, changePercent: 1.61 },
      ]
    },
    {
      id: 'liquor',
      name: '白酒',
      icon: '🍷',
      description: '白酒类股票推荐',
      stocks: [
        { code: '600519', name: '贵州茅台', price: 1680.00, change: 25.00, changePercent: 1.51 },
        { code: '000858', name: '五粮液', price: 156.80, change: 2.40, changePercent: 1.55 },
        { code: '000596', name: '古井贡酒', price: 198.50, change: 3.20, changePercent: 1.64 },
      ]
    },
    {
      id: 'auto_parts',
      name: '汽车零部件',
      icon: '🔧',
      description: '汽车零部件类股票推荐',
      stocks: [
        { code: '002594', name: '比亚迪', price: 245.80, change: 5.20, changePercent: 2.16 },
        { code: '600741', name: '华域汽车', price: 18.90, change: 0.30, changePercent: 1.61 },
      ]
    },
    {
      id: 'auto_service',
      name: '汽车服务',
      icon: '🚗',
      description: '汽车服务类股票推荐',
      stocks: [
        { code: '002594', name: '比亚迪', price: 245.80, change: 5.20, changePercent: 2.16 },
        { code: '600104', name: '上汽集团', price: 15.20, change: -0.20, changePercent: -1.30 },
      ]
    },
    {
      id: 'retail',
      name: '零售',
      icon: '🛍️',
      description: '零售类股票推荐',
      stocks: [
        { code: '000858', name: '五粮液', price: 156.80, change: 2.40, changePercent: 1.55 },
        { code: '600276', name: '恒瑞医药', price: 32.50, change: 0.80, changePercent: 2.52 },
      ]
    },
    {
      id: 'pharmaceutical',
      name: '医药',
      icon: '💊',
      description: '医药类股票推荐',
      stocks: [
        { code: '600276', name: '恒瑞医药', price: 32.50, change: 0.80, changePercent: 2.52 },
        { code: '000858', name: '五粮液', price: 156.80, change: 2.40, changePercent: 1.55 },
      ]
    },
    {
      id: 'communication',
      name: '通信设备',
      icon: '📡',
      description: '通信设备类股票推荐',
      stocks: [
        { code: '002415', name: '海康威视', price: 45.20, change: 0.80, changePercent: 1.80 },
        { code: '000858', name: '五粮液', price: 156.80, change: 2.40, changePercent: 1.55 },
      ]
    },
    {
      id: 'entertainment',
      name: '影视院线',
      icon: '🎬',
      description: '影视院线类股票推荐',
      stocks: [
        { code: '000858', name: '五粮液', price: 156.80, change: 2.40, changePercent: 1.55 },
        { code: '002415', name: '海康威视', price: 45.20, change: 0.80, changePercent: 1.80 },
      ]
    },
    {
      id: 'gaming',
      name: '游戏',
      icon: '🎮',
      description: '游戏类股票推荐',
      stocks: [
        { code: '002415', name: '海康威视', price: 45.20, change: 0.80, changePercent: 1.80 },
        { code: '600519', name: '贵州茅台', price: 1680.00, change: 25.00, changePercent: 1.51 },
      ]
    },
    {
      id: 'motor',
      name: '电机',
      icon: '⚙️',
      description: '电机类股票推荐',
      stocks: [
        { code: '002594', name: '比亚迪', price: 245.80, change: 5.20, changePercent: 2.16 },
        { code: '600741', name: '华域汽车', price: 18.90, change: 0.30, changePercent: 1.61 },
      ]
    },
    {
      id: 'consumer_electronics',
      name: '消费电子',
      icon: '📱',
      description: '消费电子类股票推荐',
      stocks: [
        { code: '002415', name: '海康威视', price: 45.20, change: 0.80, changePercent: 1.80 },
        { code: '000858', name: '五粮液', price: 156.80, change: 2.40, changePercent: 1.55 },
      ]
    },
    {
      id: 'photovoltaic',
      name: '光伏设备',
      icon: '☀️',
      description: '光伏设备类股票推荐',
      stocks: [
        { code: '300750', name: '宁德时代', price: 380.50, change: 8.50, changePercent: 2.29 },
        { code: '600519', name: '贵州茅台', price: 1680.00, change: 25.00, changePercent: 1.51 },
      ]
    },
    {
      id: 'insurance',
      name: '保险',
      icon: '🛡️',
      description: '保险类股票推荐',
      stocks: [
        { code: '000001', name: '平安银行', price: 12.50, change: 0.15, changePercent: 1.22 },
        { code: '601318', name: '中国平安', price: 48.90, change: 0.80, changePercent: 1.66 },
      ]
    },
    {
      id: 'nonferrous_metals',
      name: '有色金属',
      icon: '🥇',
      description: '有色金属类股票推荐',
      stocks: [
        { code: '600519', name: '贵州茅台', price: 1680.00, change: 25.00, changePercent: 1.51 },
        { code: '000858', name: '五粮液', price: 156.80, change: 2.40, changePercent: 1.55 },
      ]
    },
    {
      id: 'media',
      name: '文化传媒',
      icon: '📺',
      description: '文化传媒类股票推荐',
      stocks: [
        { code: '002415', name: '海康威视', price: 45.20, change: 0.80, changePercent: 1.80 },
        { code: '000858', name: '五粮液', price: 156.80, change: 2.40, changePercent: 1.55 },
      ]
    }
  ];

  // 处理板块选择
  const handleSectorClick = (sectorId: string, sectorName: string) => {
    onSectorSelect?.(sectorId, sectorName);
  };

  return (
    <div className="industry-sector-page">
      <div className="page-header">
        <h1 className="page-title">
          <span className="title-icon">🏢</span>
          行业板块推荐
        </h1>
        <p className="page-description">
          基于市场数据和AI分析，为您推荐各行业优质股票
        </p>
      </div>

      <div className="page-content">
        <div className="sectors-grid">
          {sectorConfigs.map((sector) => (
            <motion.div
              key={sector.id}
              className="sector-card"
              onClick={() => handleSectorClick(sector.id, sector.name)}
              whileHover={{ scale: 1.02, y: -5 }}
              whileTap={{ scale: 0.98 }}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.3 }}
            >
              <div className="sector-icon">{sector.icon}</div>
              <div className="sector-info">
                <h3 className="sector-name">{sector.name}</h3>
                <p className="sector-description">{sector.description}</p>
              </div>
              <div className="sector-arrow">→</div>
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default IndustrySectorPage;
