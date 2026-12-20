package hk.jobfit;

import java.util.List;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

/** My profile, stored in the "profile" collection with id "me". Edit data/profile.json to change it. */
@Document(collection = "profile")
public record Profile(
        @Id String id,
        String name,
        int yearsExperience,
        List<String> targetRoles,
        List<Language> languages,
        List<SkillLevel> skills) {

    /** level is one of: strong, some, learning. A skill that is not listed counts as none. */
    public record SkillLevel(String name, String level, String evidence) {
    }

    /** level is one of: native, fluent, intermediate, basic. */
    public record Language(String name, String level) {
    }
}
