package demo;

import java.lang.reflect.Parameter;
import jakarta.annotation.PostConstruct;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Service;

@SpringBootApplication
public class ConstructorDemo {
    public static void main(String[] args) throws NoSuchFieldException {
        var constructor = RefundService.class.getDeclaredConstructors()[0];
        for (Parameter p : constructor.getParameters()) {
            Value value = p.getAnnotation(Value.class);
            System.out.println(p.getType().getSimpleName() + " -> "
                    + (value == null ? "无 @Value" : value.value()));
        }
        var field = RefundService.class.getDeclaredField("fieldTimeout");
        System.out.println("字段注解 -> " + field.getAnnotation(Value.class).value());
        try (var context = SpringApplication.run(ConstructorDemo.class, args)) {
            var refund = context.getBean(RefundService.class);
            System.out.println("注入的是容器里的单例 = "
                    + (refund.paymentService == context.getBean(PaymentService.class)));
        }
    }

    @Bean
    @Profile("!missing")
    PaymentService paymentService() {
        return new PaymentService();
    }
}

class PaymentService {}

@Service
class RefundService {
    private final Integer timeout;
    final PaymentService paymentService;

    @Value("${refund.timeout:3000}")
    private Integer fieldTimeout;

    public RefundService(@Value("${refund.timeout:3000}") Integer timeout,
                         PaymentService paymentService) {
        this.timeout = timeout;
        this.paymentService = paymentService;
        System.out.println("构造方法 -> " + this.timeout + ", " + fieldTimeout);
    }

    @PostConstruct
    void init() {
        System.out.println("初始化回调 -> " + timeout + ", " + fieldTimeout);
    }
}
