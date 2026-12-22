package demo;

import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.core.env.ConfigurableEnvironment;

@SpringBootApplication
public class ConfigFiles {
    public static void main(String[] args) {
        try (var context = SpringApplication.run(ConfigFiles.class, args)) {
            // 打印配置来源后退出，便于重复实验。
        }
    }

    @Bean
    ApplicationRunner inspect(ConfigurableEnvironment env) {
        return args -> {
            System.out.println("结果 " + env.getProperty("refund.timeout")
                    + " / " + env.getProperty("refund.retry-count"));
            for (var source : env.getPropertySources()) {
                if (source.getName().startsWith("Config resource")) {
                    System.out.println("来源 " + source.getName());
                }
            }
        };
    }
}
