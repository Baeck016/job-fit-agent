package hk.jobfit;

import java.util.List;

/**
 * One skill I should build, ranked by how much it would lift my fit across all jobs.
 *
 * @param impact     sum over jobs of (weight x how much I am missing): must-have weight 2, nice-to-have 1
 * @param jobCount   how many jobs ask for it
 * @param jobs       up to five job titles that ask for it
 */
public record Gap(
        String skill,
        String currentLevel,
        double impact,
        int jobCount,
        List<String> jobs,
        String project,
        double days) {
}
