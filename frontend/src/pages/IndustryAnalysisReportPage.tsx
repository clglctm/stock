/**
 * 行业分析报告页面
 * ==================
 * 
 * 功能：
 * - 专门显示行业分析报告
 * - 复用技术分析页面的UI风格
 * - 支持报告的加载、显示、编辑、生成、保存
 */

import React, { useState, useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import ReportDisplaySection, { ReportDisplaySectionRef } from '../components/ReportDisplaySection';
import aiReportService, { AIReport } from '../services/aiReportService';
import './IndustryAnalysisReportPage.css';

interface IndustryAnalysisReportPageProps {
  industryId: string;
  industryName: string;
}

const IndustryAnalysisReportPage: React.FC<IndustryAnalysisReportPageProps> = ({
  industryId,
  industryName
}) => {
  const reportRef = useRef<ReportDisplaySectionRef>(null);
  const [generating, setGenerating] = useState(false);
  const [generatedContent, setGeneratedContent] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [hasReport, setHasReport] = useState<boolean | null>(null);
  const [reportKey, setReportKey] = useState(0); // 用于强制重新挂载组件

  // 检查是否存在报告
  const checkReport = async () => {
    try {
      const report = await aiReportService.getIndustryReportByName(industryName);
      if (report && report.report_status === 'completed') {
        setHasReport(true);
      } else if (report && report.report_status === 'failed') {
        setHasReport(false);
      } else {
        setHasReport(false);
      }
    } catch (error) {
      console.error('检查行业报告失败:', error);
      setHasReport(false);
    }
  };

  // 处理报告更新
  const handleReportUpdate = (report: AIReport) => {
    console.log('行业报告已更新:', report);
    setReportKey(prev => prev + 1); // 强制重新挂载以刷新数据
  };

  // 处理更新分析报告
  const handleUpdateReport = async () => {
    try {
      setGenerating(true);
      setError(null);
      setGeneratedContent('');
      
      // 使用ref来跟踪累积的内容，避免闭包问题
      let accumulatedContent = '';

      // 使用流式生成
      await aiReportService.generateIndustryReport(
        industryId,
        industryName,
        (chunk: string) => {
          accumulatedContent += chunk;
          setGeneratedContent(prev => prev + chunk);
        },
        async () => {
          console.log('行业报告生成完成，保存到数据库');
          try {
            // 使用累积的内容保存到数据库
            await aiReportService.updateIndustryReport(
              industryId,
              accumulatedContent,
              industryName
            );
            console.log('行业报告保存成功');
            
            // 强制刷新报告显示
            setReportKey(prev => prev + 1);
            setHasReport(true);
          } catch (saveError) {
            console.error('保存行业报告失败:', saveError);
            setError('保存行业报告失败');
          }
          setGenerating(false);
        },
        (error: string) => {
          console.error('生成行业报告失败:', error);
          setError(error);
          setGenerating(false);
        }
      );
    } catch (error) {
      console.error('更新行业报告失败:', error);
      setError(error instanceof Error ? error.message : '更新失败');
      setGenerating(false);
    }
  };

  // 页面加载时检查报告
  useEffect(() => {
    checkReport();
  }, [industryName]);

  return (
    <motion.div 
      className="industry-analysis-report-page"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
      transition={{ duration: 0.3 }}
    >
      {/* 错误提示 */}
      {error && (
        <div className="error-banner">
          <div className="error-content">
            <span className="error-icon">⚠️</span>
            <span className="error-text">{error}</span>
            <button 
              className="error-close" 
              onClick={() => setError(null)}
            >
              ✕
            </button>
          </div>
        </div>
      )}

      {/* 生成中提示 */}
      {generating && (
        <div className="generating-banner">
          <div className="generating-content">
            <div className="generating-spinner" />
            <span className="generating-text">
              正在生成行业分析报告，请稍候...
            </span>
          </div>
        </div>
      )}

      {/* 报告容器 */}
      <div className="report-container">
        {hasReport === false && !generating ? (
          <div className="empty-state">
            <div className="empty-content">
              <div className="empty-icon">📊</div>
              <h3 className="empty-title">暂无行业分析报告</h3>
              <p className="empty-description">
                该行业尚未生成分析报告，点击下方按钮开始生成
              </p>
              <button 
                className="generate-button"
                onClick={handleUpdateReport}
                disabled={generating}
              >
                {generating ? '生成中...' : '生成分析报告'}
              </button>
            </div>
          </div>
        ) : (
          <ReportDisplaySection
            key={reportKey}
            ref={reportRef}
            stockCode={industryId}
            stockName={industryName}
            reportType="industry"
            onReportUpdate={handleReportUpdate}
            onUpdateReport={handleUpdateReport}
          />
        )}
      </div>

      {/* 页面信息 */}
      <div className="page-info">
        <div className="info-content">
          <span className="info-text">
            行业分析报告 - {industryName} ({industryId})
          </span>
        </div>
      </div>
    </motion.div>
  );
};

export default IndustryAnalysisReportPage;
