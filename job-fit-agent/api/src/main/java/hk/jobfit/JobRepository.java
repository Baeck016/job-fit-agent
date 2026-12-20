package hk.jobfit;

import java.util.List;
import org.springframework.data.mongodb.repository.MongoRepository;
import org.springframework.data.mongodb.repository.Query;

public interface JobRepository extends MongoRepository<Job, String> {

    /** Jobs that list a skill as must-have or nice-to-have, matched case-insensitively. */
    @Query("{ $or: [ { 'mustHave': { $regex: ?0, $options: 'i' } }, { 'niceToHave': { $regex: ?0, $options: 'i' } } ] }")
    List<Job> findBySkill(String skillPattern);
}
