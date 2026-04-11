/**
 * 神奇九转筛选页面
 * ====================
 *
 * 功能：
 * - 显示筛选结果
 * - 支持重新筛选
 * - 显示筛选统计信息
 *
 * 作者: 股票分析大师团队
 * 版本: v4.0
 * 创建时间: 2025-01-14
 * 更新时间: 2026-03-04 (v4.0 UI 迁移)
 */

import React, { useCallback, useEffect, useState } from 'react';
import { V4PageWrapper, HolographicCard } from '../components/ui';
import lstmKnnService from '../services/lstmKnnService';
import { MagicNineTurnItem } from '../types/lstmKnn';
import MagicNineTurnTable from '../components/lstmKnn/MagicNineTurnTable';
import '../styles/v4-shared.css';

interface MagicNineTurnFilterPageProps {
  onBackToMain?: () => void;
  onSettingsClick?: () => void;
}

const MagicNineTurnFilterPage: React.FC<MagicNineTurnFilterPageProps> = ({
  onSettingsClick,
  onBackToMain,
}) => {
  const [magicNineTurnResults, setMagicNineTurnResults] = useState<
    MagicNineTurnItem[]
  >([]);
  const [magicNineTurnStats, setMagicNineTurnStats] = useState<{
    total: number;
    filterTime: string | null;
  }>({ total: 0, filterTime: null });

  const loadMagicNineTurnResults = useCallback(async () => {
    try {
      const response = await lstmKnnService.getMagicNineTurnResults();
      if (response.success && response.data) {
        setMagicNineTurnResults(response.data.results);
        setMagicNineTurnStats({
          total: response.data.total,
          filterTime: response.data.filter_time,
        });
      } else {
        setMagicNineTurnResults([]);
        setMagicNineTurnStats({ total: 0, filterTime: null });
      }
    } catch {
      setMagicNineTurnResults([]);
      setMagicNineTurnStats({ total: 0, filterTime: null });
    }
  }, []);

  useEffect(() => {
    loadMagicNineTurnResults();
  }, [loadMagicNineTurnResults]);

  return (
    <V4PageWrapper
      title='神奇九转筛选'
      subtitle='基于均线与成交量的智能过滤算法'
      showParticles={true}
      particleCount={35}
      backgroundColor='transparent'
      contentClassName='v4-magic-nine-content'
    >
      <style>{`
        .v4-magic-nine-content {
          padding: 0;
        }

        .v4-stats-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 1rem;
          margin-bottom: 1.5rem;
        }

        @media (max-width: 768px) {
          .v4-stats-grid {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      {/* 统计卡片 */}
      {magicNineTurnStats.total > 0 && (
        <div className='v4-stats-grid'>
          <HolographicCard
            icon='📊'
            title='筛选股票数'
            description={`${magicNineTurnStats.total} 只`}
            glowColor='orange'
            variant='default'
          >
            <div className='v4-stat-value'>{magicNineTurnStats.total}</div>
          </HolographicCard>
          <HolographicCard
            icon='⏱️'
            title='上次筛选时间'
            description={
              magicNineTurnStats.filterTime
                ? new Date(magicNineTurnStats.filterTime).toLocaleString()
                : '--'
            }
            glowColor='cyan'
            variant='default'
          >
            <div className='v4-stat-value'>{magicNineTurnStats.total}</div>
          </HolographicCard>
        </div>
      )}

      {/* 主要内容区域 */}
      <div className='v4-content-flow'>
        {/* 数据流连接线 */}
        <div className='v4-flow-line'>
          <svg width='100%' height='2'>
            <defs>
              <linearGradient
                id='flow-gradient'
                x1='0%'
                y1='0%'
                x2='100%'
                y2='0%'
              >
                <stop offset='0%' stopColor='rgba(250, 173, 20, 0.2)' />
                <stop offset='100%' stopColor='rgba(250, 173, 20, 0.6)' />
              </linearGradient>
            </defs>
            <rect
              x='0'
              y='0.5'
              width='100%'
              height='1'
              fill='url(#flow-gradient)'
            />
          </svg>
        </div>

        {/* 筛选结果 */}
        <div className='v4-section'>
          <MagicNineTurnTable
            results={magicNineTurnResults}
            isLoading={false}
          />
        </div>
      </div>
    </V4PageWrapper>
  );
};

export default MagicNineTurnFilterPage;
