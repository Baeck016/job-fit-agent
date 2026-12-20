package hk.jobfit;

import java.util.List;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

/**
 * One job ad, stored in the "jobs" collection. Salaries are per month; 0 means not stated.
 * mustHave and niceToHave hold skill names from the "skills" collection.
 */
@Document(collection = "jobs")
public record Job(
        @Id String id,
        String title,
        String company,
        String location,
        String source,          // "manual", "remotive", "arbeitnow"
        String url,
        String level,
        String employmentType,
        int salaryMin,
        int salaryMax,
        int minYears,
        List<String> mustHave,
        List<String> niceToHave,
        List<String> languagesRequired,
        String status) {         // "to apply", "applied", "skipped"
}
