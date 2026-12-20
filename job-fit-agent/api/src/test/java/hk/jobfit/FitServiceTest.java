package hk.jobfit;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import org.junit.jupiter.api.Test;

/** Plain unit tests: no Spring context, no database. */
class FitServiceTest {

    private final FitService service = new FitService();

    private final Profile me = new Profile("me", "Test", 0, List.of(),
            List.of(new Profile.Language("English", "native"), new Profile.Language("Mandarin", "basic")),
            List.of(new Profile.SkillLevel("Python", "strong", ""),
                    new Profile.SkillLevel("Java", "some", ""),
                    new Profile.SkillLevel("AWS", "learning", "")));

    private static Job job(String id, List<String> must, List<String> nice, List<String> langs, int years) {
        return new Job(id, "Job " + id, "Co", "HK", "manual", "", "graduate", "permanent",
                0, 0, years, must, nice, langs, "to apply");
    }

    @Test
    void mustHaveCountsDoubleAndLevelsAreWeighted() {
        // must: Python 2*1.0 + Docker 2*0 ; nice: Java 1*0.6  ->  2.6 / 5 = 0.52
        Fit fit = service.fit(job("j1", List.of("Python", "Docker"), List.of("Java"), List.of(), 0), me);

        assertEquals(0.52, fit.score());
        assertEquals(List.of("Python"), fit.mustMatched());
        assertEquals(List.of("Docker"), fit.mustMissing());
        assertEquals(List.of("Java"), fit.weak());
    }

    @Test
    void skillNamesIgnoreCase() {
        Fit fit = service.fit(job("j2", List.of("python"), List.of(), List.of(), 0), me);

        assertEquals(1.0, fit.score());
    }

    @Test
    void basicLanguageAndYearsAreBlockers() {
        Fit fit = service.fit(job("j3", List.of("Python"), List.of(), List.of("Mandarin", "Cantonese"), 3), me);

        assertEquals(List.of("Needs Mandarin (mine: basic)", "Needs Cantonese", "Asks for 3+ years of experience"),
                fit.blockers());
    }

    @Test
    void rankPutsBlockedJobsLastAndCanHideApplied() {
        Job strong = job("a", List.of("Python"), List.of(), List.of(), 0);
        Job weak = job("b", List.of("Docker"), List.of(), List.of(), 0);
        Job blocked = job("c", List.of("Python"), List.of(), List.of("Cantonese"), 0);
        Job applied = new Job("d", "Applied job", "Co", "HK", "manual", "", "graduate", "permanent",
                0, 0, 0, List.of("Python"), List.of(), List.of(), "applied");

        List<String> all = service.rank(List.of(blocked, weak, strong, applied), me, true)
                .stream().map(Fit::jobId).toList();
        List<String> open = service.rank(List.of(blocked, weak, strong, applied), me, false)
                .stream().map(Fit::jobId).toList();

        assertEquals("c", all.get(all.size() - 1));
        assertEquals(List.of("a", "b", "c"), open);
    }

    @Test
    void gapsRankByImpactAndSkipBlockedJobs() {
        List<Job> jobs = List.of(
                job("1", List.of("Docker", "Java"), List.of(), List.of(), 0),
                job("2", List.of("Docker"), List.of("AWS"), List.of(), 0),
                job("3", List.of("Kubernetes"), List.of(), List.of("Cantonese"), 0));
        List<Skill> dict = List.of(new Skill("Docker", List.of("docker"), "Containerise a repo", 1));

        List<Gap> gaps = service.gaps(jobs, me, dict);

        // Docker: 2*1 + 2*1 = 4 ; Java: 2*0.4 = 0.8 ; AWS: 1*0.7 = 0.7 ; Kubernetes skipped (blocked job)
        assertEquals(List.of("Docker", "Java", "AWS"), gaps.stream().map(Gap::skill).toList());
        assertEquals(4.0, gaps.get(0).impact());
        assertEquals(2, gaps.get(0).jobCount());
        assertEquals("Containerise a repo", gaps.get(0).project());
        assertEquals("none", gaps.get(0).currentLevel());
        assertTrue(gaps.get(1).project().startsWith("No project idea"));
    }
}
