/**
 * 并发控制工具
 * ===============
 * 
 * 提供Promise并发数量控制功能
 * 用于批量预测时限制同时进行的请求数量
 * 
 * 作者: 股票分析大师团队
 * 版本: v1.0
 * 创建时间: 2025-10-09
 */

/**
 * 限制Promise并发执行数量
 * 
 * @param tasks - 任务函数数组，每个函数返回Promise
 * @param limit - 最大并发数
 * @param onProgress - 进度回调函数
 * @returns Promise数组的结果
 * 
 * @example
 * ```typescript
 * const tasks = stocks.map(stock => 
 *   () => predictStock(stock)
 * );
 * const results = await limitConcurrency(tasks, 5, (completed, total) => {
 *   console.log(`Progress: ${completed}/${total}`);
 * });
 * ```
 */
export async function limitConcurrency<T>(
  tasks: (() => Promise<T>)[],
  limit: number,
  onProgress?: (completed: number, total: number) => void
): Promise<T[]> {
  const results: T[] = [];
  const executing: Promise<void>[] = [];
  let completed = 0;
  const total = tasks.length;

  for (const [index, task] of tasks.entries()) {
    // 创建任务Promise
    const promise = (async () => {
      try {
        const result = await task();
        results[index] = result;
      } catch (error) {
        // 即使失败也要记录结果（作为rejected状态）
        results[index] = error as any;
        throw error;
      } finally {
        completed++;
        if (onProgress) {
          onProgress(completed, total);
        }
      }
    })();

    // 添加到执行队列
    const wrappedPromise = promise.then(
      () => {
        // 完成后从执行队列中移除
        const index = executing.indexOf(wrappedPromise);
        if (index > -1) {
          executing.splice(index, 1);
        }
      },
      () => {
        // 错误后也要从队列中移除
        const index = executing.indexOf(wrappedPromise);
        if (index > -1) {
          executing.splice(index, 1);
        }
      }
    );

    executing.push(wrappedPromise);

    // 如果达到并发限制，等待一个任务完成
    if (executing.length >= limit) {
      await Promise.race(executing);
    }
  }

  // 等待所有剩余任务完成
  await Promise.allSettled(executing);

  return results;
}

/**
 * 批量执行任务，支持错误容忍
 * 
 * @param tasks - 任务函数数组
 * @param limit - 最大并发数
 * @param onProgress - 进度回调
 * @param onItemComplete - 单个任务完成回调
 * @returns 包含成功和失败结果的对象
 */
export async function batchExecute<T>(
  tasks: (() => Promise<T>)[],
  limit: number = 5,
  onProgress?: (completed: number, total: number) => void,
  onItemComplete?: (result: T | Error, index: number) => void
): Promise<{
  successes: T[];
  failures: { index: number; error: Error }[];
  results: (T | Error)[];
}> {
  const results: (T | Error)[] = [];
  const successes: T[] = [];
  const failures: { index: number; error: Error }[] = [];
  const executing: Promise<void>[] = [];
  let completed = 0;
  const total = tasks.length;

  for (const [index, task] of tasks.entries()) {
    const promise = (async () => {
      try {
        const result = await task();
        results[index] = result;
        successes.push(result);
        
        if (onItemComplete) {
          onItemComplete(result, index);
        }
      } catch (error) {
        const err = error instanceof Error ? error : new Error(String(error));
        results[index] = err;
        failures.push({ index, error: err });
        
        if (onItemComplete) {
          onItemComplete(err, index);
        }
      } finally {
        completed++;
        if (onProgress) {
          onProgress(completed, total);
        }
      }
    })();

    const wrappedPromise = promise.then(
      () => {
        const idx = executing.indexOf(wrappedPromise);
        if (idx > -1) executing.splice(idx, 1);
      },
      () => {
        const idx = executing.indexOf(wrappedPromise);
        if (idx > -1) executing.splice(idx, 1);
      }
    );

    executing.push(wrappedPromise);

    if (executing.length >= limit) {
      await Promise.race(executing);
    }
  }

  await Promise.allSettled(executing);

  return { successes, failures, results };
}

