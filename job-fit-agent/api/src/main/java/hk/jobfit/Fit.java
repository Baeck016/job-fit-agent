package hk.jobfit;

import java.util.List;

/**
 * How well I fit one job.
 *
 * @param score     0.0 to 1.0. Must-have skills count double; strong = 1, some = 0.6, learning = 0.3.
 * @param weak      skills I have only at "some" or "learning" level
 * @param blockers  hard problems the score does not show: a required language or years of experience
 */
public record Fit(
        String jobId,
        String title,
        String company,
        String status,
        double score,
        List<String> mustMatched,
        List<String> mustMissing,
        List<String> niceMatched,
        List<String> niceMissing,
        List<String> weak,
        List<String> blockers,
        String url) {
}
