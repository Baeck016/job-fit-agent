package hk.jobfit;

import java.util.List;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

/** One skill in the dictionary: other names it goes by, and a quick project to build it. */
@Document(collection = "skills")
public record Skill(
        @Id String id,
        List<String> aliases,
        String project,
        double days) {
}
