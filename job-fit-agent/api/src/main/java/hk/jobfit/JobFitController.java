package hk.jobfit;

import java.util.List;
import java.util.regex.Pattern;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api")
public class JobFitController {

    static final String PROFILE_ID = "me";
    static final int MAX_LIMIT = 100;

    private final JobRepository jobs;
    private final ProfileRepository profiles;
    private final SkillRepository skills;
    private final FitService fitService;

    public JobFitController(JobRepository jobs, ProfileRepository profiles, SkillRepository skills,
                            FitService fitService) {
        this.jobs = jobs;
        this.profiles = profiles;
        this.skills = skills;
        this.fitService = fitService;
    }

    /** GET /api/jobs, or /api/jobs?skill=Docker for jobs that ask for a skill. */
    @GetMapping("/jobs")
    public List<Job> listJobs(@RequestParam(required = false) String skill) {
        if (skill != null && !skill.isBlank()) {
            // Exact skill name, any case. Pattern.quote stops user input being read as a regex.
            return jobs.findBySkill("^" + Pattern.quote(skill.trim()) + "$");
        }
        return jobs.findAll();
    }

    @GetMapping("/jobs/{id}")
    public Job getJob(@PathVariable String id) {
        return jobs.findById(id).orElseThrow(() -> notFound("job " + id));
    }

    @GetMapping("/profile")
    public Profile getProfile() {
        return profiles.findById(PROFILE_ID).orElseThrow(() -> notFound("profile (load data/profile.json)"));
    }

    /** GET /api/jobs/{id}/fit: my fit for one job, with matched and missing skills. */
    @GetMapping("/jobs/{id}/fit")
    public Fit fitForJob(@PathVariable String id) {
        return fitService.fit(getJob(id), getProfile());
    }

    /** GET /api/fit?limit=10&includeApplied=false: jobs ranked by my fit, best first. */
    @GetMapping("/fit")
    public List<Fit> rankedFit(@RequestParam(defaultValue = "20") int limit,
                               @RequestParam(defaultValue = "true") boolean includeApplied) {
        checkLimit(limit);
        return fitService.rank(jobs.findAll(), getProfile(), includeApplied).stream().limit(limit).toList();
    }

    /** GET /api/gaps?limit=10: skills that would lift my fit most across all jobs, with a project for each. */
    @GetMapping("/gaps")
    public List<Gap> gaps(@RequestParam(defaultValue = "10") int limit) {
        checkLimit(limit);
        return fitService.gaps(jobs.findAll(), getProfile(), skills.findAll()).stream().limit(limit).toList();
    }

    private static void checkLimit(int limit) {
        if (limit < 1 || limit > MAX_LIMIT) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "limit must be between 1 and " + MAX_LIMIT);
        }
    }

    private static ResponseStatusException notFound(String what) {
        return new ResponseStatusException(HttpStatus.NOT_FOUND, "Not found: " + what);
    }
}
