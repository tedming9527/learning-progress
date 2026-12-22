package demo;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.core.env.Environment;

@SpringBootApplication
public class RefundDemo {
    public static void main(String[] args) {
        try (var context = SpringApplication.run(RefundDemo.class, args)) {
            // 输出配置后关闭，不调用外部系统。
        }
    }

    @Bean
    ApplicationRunner show(@Value("${refund.timeout}") Integer timeout, Environment env) {
        return args -> System.out.println("timeout=" + timeout
                + " activeProfiles=[" + String.join(",", env.getActiveProfiles()) + "]");
    }
}
