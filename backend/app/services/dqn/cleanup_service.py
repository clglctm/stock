"""
DQN清理服务
===========
负责清理DQN相关的历史数据，确保每个股票只保留最新版本
"""

import logging
import os
from typing import Dict, List, Any, Optional
from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_

from app.models.dqn_model import (
    DQNTrainingConfig,
    DQNModelVersion,
    DQNTradingSignal,
    DQNTrainingHistory
)

logger = logging.getLogger(__name__)


class DQNCleanupService:
    """DQN清理服务"""
    
    def __init__(self, db: Session):
        """
        初始化清理服务
        
        Args:
            db: 数据库会话
        """
        self.db = db
        logger.info("DQN清理服务初始化完成")
    
    async def cleanup_old_model_versions(
        self,
        stock_code: str,
        keep_version_id: int
    ) -> Dict[str, Any]:
        """
        清理旧的模型版本，只保留指定的版本
        
        Args:
            stock_code: 股票代码
            keep_version_id: 要保留的模型版本ID
            
        Returns:
            清理结果字典
        """
        try:
            # 查询该股票所有已完成的模型版本
            all_versions = self.db.query(DQNModelVersion).filter(
                and_(
                    DQNModelVersion.stock_code == stock_code,
                    DQNModelVersion.status == "completed"
                )
            ).order_by(desc(DQNModelVersion.created_at)).all()
            
            if not all_versions:
                logger.info(f"股票 {stock_code} 没有已完成的模型版本，无需清理")
                return {
                    "success": True,
                    "stock_code": stock_code,
                    "deleted_versions": 0,
                    "deleted_files": 0
                }
            
            # 找到要保留的版本
            keep_version = None
            old_versions = []
            for version in all_versions:
                if version.id == keep_version_id:
                    keep_version = version
                else:
                    old_versions.append(version)
            
            if not keep_version:
                logger.warning(f"未找到要保留的模型版本 ID={keep_version_id}，跳过清理")
                return {
                    "success": False,
                    "stock_code": stock_code,
                    "error": f"未找到要保留的模型版本 ID={keep_version_id}",
                    "deleted_versions": 0,
                    "deleted_files": 0
                }
            
            deleted_versions_count = 0
            deleted_files_count = 0
            
            # 删除旧版本
            for old_version in old_versions:
                try:
                    # 先删除关联的交易信号
                    signals_deleted = self.db.query(DQNTradingSignal).filter(
                        DQNTradingSignal.model_version_id == old_version.id
                    ).delete(synchronize_session=False)
                    
                    if signals_deleted > 0:
                        logger.info(f"删除模型版本 {old_version.id} 关联的 {signals_deleted} 条交易信号")
                    
                    # 先删除关联的训练历史记录（避免外键约束错误）
                    history_deleted = self.db.query(DQNTrainingHistory).filter(
                        DQNTrainingHistory.model_version_id == old_version.id
                    ).delete(synchronize_session=False)
                    
                    if history_deleted > 0:
                        logger.info(f"删除模型版本 {old_version.id} 关联的 {history_deleted} 条训练历史记录")
                    
                    # 删除模型文件
                    if old_version.model_path:
                        if self._delete_model_files(old_version.model_path):
                            deleted_files_count += 1
                    
                    # 删除模型版本记录
                    self.db.delete(old_version)
                    deleted_versions_count += 1
                    
                    logger.info(f"删除旧模型版本: ID={old_version.id}, version={old_version.version}, path={old_version.model_path}")
                    
                except Exception as e:
                    logger.error(f"删除模型版本 {old_version.id} 失败: {e}", exc_info=True)
                    # 继续处理下一个版本
            
            # 提交删除操作
            self.db.commit()
            
            logger.info(f"清理完成: 股票 {stock_code}, 删除 {deleted_versions_count} 个模型版本, {deleted_files_count} 个模型文件")
            
            return {
                "success": True,
                "stock_code": stock_code,
                "kept_version_id": keep_version_id,
                "deleted_versions": deleted_versions_count,
                "deleted_files": deleted_files_count
            }
            
        except Exception as e:
            logger.error(f"清理模型版本失败: {e}", exc_info=True)
            self.db.rollback()
            return {
                "success": False,
                "stock_code": stock_code,
                "error": str(e),
                "deleted_versions": 0,
                "deleted_files": 0
            }
    
    async def cleanup_old_trading_signals(
        self,
        stock_code: str,
        keep_signal_id: int
    ) -> Dict[str, Any]:
        """
        清理旧的交易信号，只保留指定的信号
        
        Args:
            stock_code: 股票代码
            keep_signal_id: 要保留的交易信号ID
            
        Returns:
            清理结果字典
        """
        try:
            # 查询该股票所有交易信号
            all_signals = self.db.query(DQNTradingSignal).filter(
                DQNTradingSignal.stock_code == stock_code
            ).order_by(desc(DQNTradingSignal.created_at)).all()
            
            if not all_signals:
                logger.info(f"股票 {stock_code} 没有交易信号，无需清理")
                return {
                    "success": True,
                    "stock_code": stock_code,
                    "deleted_signals": 0
                }
            
            # 找到要保留的信号
            keep_signal = None
            old_signals = []
            for signal in all_signals:
                if signal.id == keep_signal_id:
                    keep_signal = signal
                else:
                    old_signals.append(signal)
            
            if not keep_signal:
                logger.warning(f"未找到要保留的交易信号 ID={keep_signal_id}，跳过清理")
                return {
                    "success": False,
                    "stock_code": stock_code,
                    "error": f"未找到要保留的交易信号 ID={keep_signal_id}",
                    "deleted_signals": 0
                }
            
            # 删除旧信号
            deleted_count = 0
            for old_signal in old_signals:
                try:
                    self.db.delete(old_signal)
                    deleted_count += 1
                    logger.debug(f"删除旧交易信号: ID={old_signal.id}, date={old_signal.trade_date}")
                except Exception as e:
                    logger.error(f"删除交易信号 {old_signal.id} 失败: {e}", exc_info=True)
            
            # 提交删除操作
            self.db.commit()
            
            logger.info(f"清理完成: 股票 {stock_code}, 删除 {deleted_count} 条交易信号")
            
            return {
                "success": True,
                "stock_code": stock_code,
                "kept_signal_id": keep_signal_id,
                "deleted_signals": deleted_count
            }
            
        except Exception as e:
            logger.error(f"清理交易信号失败: {e}", exc_info=True)
            self.db.rollback()
            return {
                "success": False,
                "stock_code": stock_code,
                "error": str(e),
                "deleted_signals": 0
            }
    
    async def cleanup_old_training_configs(
        self,
        stock_code: str,
        keep_config_id: int
    ) -> Dict[str, Any]:
        """
        清理旧的训练配置，只保留指定的配置
        
        Args:
            stock_code: 股票代码
            keep_config_id: 要保留的训练配置ID
            
        Returns:
            清理结果字典
        """
        try:
            # 查询该股票所有训练配置
            all_configs = self.db.query(DQNTrainingConfig).filter(
                DQNTrainingConfig.stock_code == stock_code
            ).order_by(desc(DQNTrainingConfig.created_at)).all()
            
            if not all_configs:
                logger.info(f"股票 {stock_code} 没有训练配置，无需清理")
                return {
                    "success": True,
                    "stock_code": stock_code,
                    "deleted_configs": 0
                }
            
            # 找到要保留的配置
            keep_config = None
            old_configs = []
            for config in all_configs:
                if config.id == keep_config_id:
                    keep_config = config
                else:
                    old_configs.append(config)
            
            if not keep_config:
                logger.warning(f"未找到要保留的训练配置 ID={keep_config_id}，跳过清理")
                return {
                    "success": False,
                    "stock_code": stock_code,
                    "error": f"未找到要保留的训练配置 ID={keep_config_id}",
                    "deleted_configs": 0
                }
            
            # 检查旧配置是否有关联的模型版本
            deleted_count = 0
            for old_config in old_configs:
                try:
                    # 检查是否有模型版本关联到此配置
                    associated_versions = self.db.query(DQNModelVersion).filter(
                        DQNModelVersion.config_id == old_config.id
                    ).count()
                    
                    if associated_versions > 0:
                        logger.warning(f"训练配置 {old_config.id} 关联了 {associated_versions} 个模型版本，跳过删除")
                        continue
                    
                    # 删除旧配置
                    self.db.delete(old_config)
                    deleted_count += 1
                    logger.debug(f"删除旧训练配置: ID={old_config.id}, name={old_config.config_name}")
                    
                except Exception as e:
                    logger.error(f"删除训练配置 {old_config.id} 失败: {e}", exc_info=True)
            
            # 提交删除操作
            self.db.commit()
            
            logger.info(f"清理完成: 股票 {stock_code}, 删除 {deleted_count} 个训练配置")
            
            return {
                "success": True,
                "stock_code": stock_code,
                "kept_config_id": keep_config_id,
                "deleted_configs": deleted_count
            }
            
        except Exception as e:
            logger.error(f"清理训练配置失败: {e}", exc_info=True)
            self.db.rollback()
            return {
                "success": False,
                "stock_code": stock_code,
                "error": str(e),
                "deleted_configs": 0
            }
    
    def _delete_model_files(self, model_path: str) -> bool:
        """
        删除模型文件（包括 .zip 和对应的 .json 元数据文件）
        
        Args:
            model_path: 模型文件路径
            
        Returns:
            是否成功删除
        """
        try:
            if not model_path:
                return False
            
            model_file = Path(model_path)
            if not model_file.exists():
                logger.warning(f"模型文件不存在: {model_path}")
                return False
            
            # 获取元数据文件路径
            metadata_path = self._get_metadata_path(model_path)
            metadata_file = Path(metadata_path)
            
            deleted_count = 0
            
            # 删除模型文件
            try:
                model_file.unlink()
                deleted_count += 1
                logger.debug(f"删除模型文件: {model_path}")
            except Exception as e:
                logger.warning(f"删除模型文件失败 {model_path}: {e}")
            
            # 删除元数据文件
            if metadata_file.exists():
                try:
                    metadata_file.unlink()
                    deleted_count += 1
                    logger.debug(f"删除元数据文件: {metadata_path}")
                except Exception as e:
                    logger.warning(f"删除元数据文件失败 {metadata_path}: {e}")
            
            # 检查目录是否为空，如果为空则删除
            model_dir = model_file.parent
            if model_dir.exists() and model_dir.is_dir():
                try:
                    # 检查目录中是否还有其他文件
                    remaining_files = list(model_dir.iterdir())
                    if not remaining_files:
                        model_dir.rmdir()
                        logger.debug(f"删除空目录: {model_dir}")
                except Exception as e:
                    logger.debug(f"删除目录失败（可能非空）: {model_dir}, {e}")
            
            return deleted_count > 0
            
        except Exception as e:
            logger.error(f"删除模型文件失败: {e}", exc_info=True)
            return False
    
    def _get_metadata_path(self, model_path: str) -> str:
        """
        从模型文件路径获取元数据文件路径
        
        Args:
            model_path: 模型文件路径，如 "backend/models/dqn/000547/model_航天发展_20260108.zip"
            
        Returns:
            元数据文件路径，如 "backend/models/dqn/000547/metadata_航天发展_20260108.json"
        """
        # 将 model_ 替换为 metadata_，.zip 替换为 .json
        metadata_path = model_path.replace("model_", "metadata_").replace(".zip", ".json")
        return metadata_path
    
    async def cleanup_all_for_stock(self, stock_code: str) -> Dict[str, Any]:
        """
        清理指定股票的所有历史数据，只保留最新版本
        
        Args:
            stock_code: 股票代码
            
        Returns:
            清理结果字典
        """
        try:
            logger.info(f"开始清理股票 {stock_code} 的所有历史数据")
            
            result = {
                "success": True,
                "stock_code": stock_code,
                "model_versions": {},
                "trading_signals": {},
                "training_configs": {}
            }
            
            # 1. 清理模型版本
            latest_version = self.db.query(DQNModelVersion).filter(
                and_(
                    DQNModelVersion.stock_code == stock_code,
                    DQNModelVersion.status == "completed"
                )
            ).order_by(desc(DQNModelVersion.created_at)).first()
            
            if latest_version:
                model_result = await self.cleanup_old_model_versions(
                    stock_code=stock_code,
                    keep_version_id=latest_version.id
                )
                result["model_versions"] = model_result
            else:
                result["model_versions"] = {
                    "success": True,
                    "message": "没有已完成的模型版本"
                }
            
            # 2. 清理交易信号
            latest_signal = self.db.query(DQNTradingSignal).filter(
                DQNTradingSignal.stock_code == stock_code
            ).order_by(desc(DQNTradingSignal.created_at)).first()
            
            if latest_signal:
                signal_result = await self.cleanup_old_trading_signals(
                    stock_code=stock_code,
                    keep_signal_id=latest_signal.id
                )
                result["trading_signals"] = signal_result
            else:
                result["trading_signals"] = {
                    "success": True,
                    "message": "没有交易信号"
                }
            
            # 3. 清理训练配置
            latest_config = self.db.query(DQNTrainingConfig).filter(
                DQNTrainingConfig.stock_code == stock_code
            ).order_by(desc(DQNTrainingConfig.created_at)).first()
            
            if latest_config:
                config_result = await self.cleanup_old_training_configs(
                    stock_code=stock_code,
                    keep_config_id=latest_config.id
                )
                result["training_configs"] = config_result
            else:
                result["training_configs"] = {
                    "success": True,
                    "message": "没有训练配置"
                }
            
            logger.info(f"股票 {stock_code} 的历史数据清理完成")
            
            return result
            
        except Exception as e:
            logger.error(f"清理股票 {stock_code} 的历史数据失败: {e}", exc_info=True)
            return {
                "success": False,
                "stock_code": stock_code,
                "error": str(e)
            }
    
    async def cleanup_all_stocks(self) -> Dict[str, Any]:
        """
        清理所有股票的历史数据，只保留每个股票的最新版本
        
        Returns:
            清理结果字典
        """
        try:
            logger.info("开始清理所有股票的历史数据")
            
            # 获取所有有DQN数据的股票代码
            stock_codes = set()
            
            # 从模型版本表获取
            model_stocks = self.db.query(DQNModelVersion.stock_code).distinct().all()
            stock_codes.update([row[0] for row in model_stocks])
            
            # 从交易信号表获取
            signal_stocks = self.db.query(DQNTradingSignal.stock_code).distinct().all()
            stock_codes.update([row[0] for row in signal_stocks])
            
            # 从训练配置表获取
            config_stocks = self.db.query(DQNTrainingConfig.stock_code).distinct().all()
            stock_codes.update([row[0] for row in config_stocks])
            
            total_stocks = len(stock_codes)
            logger.info(f"找到 {total_stocks} 个股票需要清理")
            
            results = []
            success_count = 0
            fail_count = 0
            
            for stock_code in stock_codes:
                try:
                    result = await self.cleanup_all_for_stock(stock_code)
                    results.append(result)
                    if result.get("success"):
                        success_count += 1
                    else:
                        fail_count += 1
                except Exception as e:
                    logger.error(f"清理股票 {stock_code} 失败: {e}", exc_info=True)
                    fail_count += 1
                    results.append({
                        "success": False,
                        "stock_code": stock_code,
                        "error": str(e)
                    })
            
            logger.info(f"所有股票的历史数据清理完成: 成功 {success_count} 个, 失败 {fail_count} 个")
            
            return {
                "success": True,
                "total_stocks": total_stocks,
                "success_count": success_count,
                "fail_count": fail_count,
                "results": results
            }
            
        except Exception as e:
            logger.error(f"清理所有股票的历史数据失败: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    async def clear_all_for_stock(self, stock_code: str) -> Dict[str, Any]:
        """
        清除指定股票的所有数据（包括模型、信号、配置等）
        与 cleanup_all_for_stock 不同，此方法删除所有数据，不保留最新版本
        
        Args:
            stock_code: 股票代码
            
        Returns:
            清理结果字典
        """
        try:
            logger.info(f"开始清除股票 {stock_code} 的所有数据")
            
            deleted_models = 0
            deleted_signals = 0
            deleted_configs = 0
            deleted_files = 0
            
            # 1. 删除所有模型版本及其文件
            all_versions = self.db.query(DQNModelVersion).filter(
                DQNModelVersion.stock_code == stock_code
            ).all()
            
            for version in all_versions:
                try:
                    # 先删除关联的交易信号
                    signals_deleted = self.db.query(DQNTradingSignal).filter(
                        DQNTradingSignal.model_version_id == version.id
                    ).delete(synchronize_session=False)
                    deleted_signals += signals_deleted
                    
                    # 先删除关联的训练历史记录
                    history_deleted = self.db.query(DQNTrainingHistory).filter(
                        DQNTrainingHistory.model_version_id == version.id
                    ).delete(synchronize_session=False)
                    
                    # 删除模型文件
                    if version.model_path:
                        if self._delete_model_files(version.model_path):
                            deleted_files += 1
                    
                    # 删除模型版本记录
                    self.db.delete(version)
                    deleted_models += 1
                    
                    logger.debug(f"删除模型版本: ID={version.id}, version={version.version}")
                except Exception as e:
                    logger.error(f"删除模型版本 {version.id} 失败: {e}", exc_info=True)
            
            # 2. 删除所有交易信号（可能还有未关联模型版本的信号）
            remaining_signals = self.db.query(DQNTradingSignal).filter(
                DQNTradingSignal.stock_code == stock_code
            ).all()
            
            for signal in remaining_signals:
                try:
                    self.db.delete(signal)
                    deleted_signals += 1
                except Exception as e:
                    logger.error(f"删除交易信号 {signal.id} 失败: {e}", exc_info=True)
            
            # 3. 删除所有训练配置（检查是否有关联的模型版本）
            all_configs = self.db.query(DQNTrainingConfig).filter(
                DQNTrainingConfig.stock_code == stock_code
            ).all()
            
            for config in all_configs:
                try:
                    # 检查是否有模型版本关联到此配置
                    associated_versions = self.db.query(DQNModelVersion).filter(
                        DQNModelVersion.config_id == config.id
                    ).count()
                    
                    if associated_versions > 0:
                        # 如果有关联的模型版本，应该已经被删除了，这里只是检查
                        logger.debug(f"训练配置 {config.id} 关联的模型版本应该已被删除")
                    
                    # 删除配置
                    self.db.delete(config)
                    deleted_configs += 1
                    logger.debug(f"删除训练配置: ID={config.id}, name={config.config_name}")
                except Exception as e:
                    logger.error(f"删除训练配置 {config.id} 失败: {e}", exc_info=True)
            
            # 提交所有删除操作
            self.db.commit()
            
            logger.info(
                f"清除完成: 股票 {stock_code}, "
                f"删除 {deleted_models} 个模型版本, "
                f"{deleted_signals} 条交易信号, "
                f"{deleted_configs} 个训练配置, "
                f"{deleted_files} 个模型文件"
            )
            
            return {
                "success": True,
                "stock_code": stock_code,
                "deleted_models": deleted_models,
                "deleted_signals": deleted_signals,
                "deleted_configs": deleted_configs,
                "deleted_files": deleted_files,
                "message": f"成功清除股票 {stock_code} 的所有数据"
            }
            
        except Exception as e:
            logger.error(f"清除股票 {stock_code} 的所有数据失败: {e}", exc_info=True)
            self.db.rollback()
            return {
                "success": False,
                "stock_code": stock_code,
                "error": str(e),
                "deleted_models": 0,
                "deleted_signals": 0,
                "deleted_configs": 0,
                "deleted_files": 0
            }
