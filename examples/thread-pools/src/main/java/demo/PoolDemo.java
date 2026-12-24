package demo;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.task.TaskRejectedException;
import org.springframework.scheduling.concurrent.ThreadPoolTaskExecutor;
import org.springframework.stereotype.Service;

@SpringBootApplication
public class PoolDemo {
    public static void main(String[] args) throws Exception {
        try (var ctx = SpringApplication.run(PoolDemo.class, args)) {
            var goods = ctx.getBean(GoodsService.class);
            var stock = ctx.getBean(StockService.class);
            var export = ctx.getBean("exportExecutor", ThreadPoolTaskExecutor.class);
            check(ThreadPoolFactory.calls.get() == 2, "工厂共调用 2 次");
            check(goods.pool == stock.pool, "商品和库存共用同一个线程池");
            check(goods.pool != export, "商品和导出使用不同线程池");

            var started = new CountDownLatch(1);
            var release = new CountDownLatch(1);
            try {
                export.execute(() -> {
                    started.countDown();
                    try {
                        release.await();
                    } catch (InterruptedException e) {
                        Thread.currentThread().interrupt();
                    }
                });
                check(started.await(5, TimeUnit.SECONDS), "导出任务 1 正在执行");
                export.execute(() -> {});
                check(export.getThreadPoolExecutor().getQueue().size() == 1, "导出任务 2 正在排队");
                try {
                    export.execute(() -> {});
                    throw new AssertionError("导出任务 3 应被拒绝");
                } catch (TaskRejectedException expected) {
                    System.out.println("导出任务 3 被拒绝");
                }
                check(goods.workerName().startsWith("goods-"), "导出池仍满，商品任务已执行");
            } finally {
                release.countDown();
            }
        }
    }

    static void check(boolean result, String message) {
        if (!result) throw new AssertionError(message);
        System.out.println(message);
    }
}

final class ThreadPoolFactory {
    private ThreadPoolFactory() {}
    static final AtomicInteger calls = new AtomicInteger();

    static ThreadPoolTaskExecutor create(String name, int core, int max, int capacity) {
        if (core < 1 || max < core || capacity < 1) {
            throw new IllegalArgumentException("线程池参数不合法");
        }
        calls.incrementAndGet();
        var pool = new ThreadPoolTaskExecutor();
        pool.setThreadNamePrefix(name + "-");
        pool.setCorePoolSize(core);
        pool.setMaxPoolSize(max);
        pool.setQueueCapacity(capacity);
        pool.setKeepAliveSeconds(60);
        pool.setRejectedExecutionHandler(new ThreadPoolExecutor.AbortPolicy());
        return pool;
    }
}

@Configuration
class GoodsExecutorConfig {
    @Bean
    ThreadPoolTaskExecutor goodsExecutor() {
        return ThreadPoolFactory.create("goods", 2, 4, 10);
    }
}

@Configuration
class ExportExecutorConfig {
    @Bean
    ThreadPoolTaskExecutor exportExecutor() {
        return ThreadPoolFactory.create("export", 1, 1, 1);
    }
}

@Service
class GoodsService {
    final ThreadPoolTaskExecutor pool;

    GoodsService(@Qualifier("goodsExecutor") ThreadPoolTaskExecutor pool) {
        this.pool = pool;
    }

    String workerName() throws Exception {
        return pool.submit(() -> Thread.currentThread().getName()).get(5, TimeUnit.SECONDS);
    }
}

@Service
class StockService {
    final ThreadPoolTaskExecutor pool;

    StockService(@Qualifier("goodsExecutor") ThreadPoolTaskExecutor pool) {
        this.pool = pool;
    }
}
