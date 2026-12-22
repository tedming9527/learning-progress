package demo;

import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.web.servlet.context.ServletWebServerApplicationContext;
import org.springframework.context.annotation.Bean;
import org.springframework.core.env.Environment;

@SpringBootApplication
public class PortDemo {
    public static void main(String[] args) {
        try (var context = SpringApplication.run(PortDemo.class, args)) {
            // 演示完成即关闭，便于用同一个 jar 连续运行四次。
        }
    }

    @Bean
    ApplicationRunner showPort(Environment env, ServletWebServerApplicationContext context) {
        return args -> {
            System.out.println("系统环境变量 = " + System.getenv("SERVER_PORT"));
            System.out.println("JVM 系统属性 = " + System.getProperty("server.port"));
            System.out.println("应用参数 = " + args.getOptionValues("server.port"));
            System.out.println("Spring 最终配置 = " + env.getProperty("server.port"));
            System.out.println("实际监听端口 = " + context.getWebServer().getPort());
        };
    }
}
