package hk.jobfit;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.springframework.stereotype.Service;

/** Scores my fit for jobs and ranks my skill gaps. Plain Java, so it is easy to unit-test. */
@Service
public class FitService {

    static final double MUST_WEIGHT = 2.0;
    static final double NICE_WEIGHT = 1.0;
    static final Map<String, Double> SKILL_LEVELS = Map.of("strong", 1.0, "some", 0.6, "learning", 0.3);
    static final Set<String> GOOD_ENOUGH_LANGUAGE = Set.of("native", "fluent");

    // ---------- fit for one job ----------

    public Fit fit(Job job, Profile me) {
        Map<String, Double> mine = skillLevels(me);
        List<String> must = orEmpty(job.mustHave());
        List<String> nice = orEmpty(job.niceToHave());

        double earned = 0;
        double possible = 0;
        for (String s : must) {
            earned += MUST_WEIGHT * mine.getOrDefault(key(s), 0.0);
            possible += MUST_WEIGHT;
        }
        for (String s : nice) {
            earned += NICE_WEIGHT * mine.getOrDefault(key(s), 0.0);
            possible += NICE_WEIGHT;
        }
        double score = possible == 0 ? 1.0 : earned / possible;

        List<String> weak = new ArrayList<>();
        for (String s : concat(must, nice)) {
            double level = mine.getOrDefault(key(s), 0.0);
            if (level > 0 && level < 1.0) {
                weak.add(s);
            }
        }

        return new Fit(job.id(), job.title(), job.company(), job.status(), round(score),
                has(must, mine), lacks(must, mine), has(nice, mine), lacks(nice, mine),
                weak, blockers(job, me), job.url());
    }

    /** Hard problems: languages I don't speak well enough, or more years of experience than I have. */
    List<String> blockers(Job job, Profile me) {
        List<String> out = new ArrayList<>();
        Map<String, String> spoken = orEmpty(me.languages()).stream()
                .collect(Collectors.toMap(l -> key(l.name()), l -> key(l.level()), (a, b) -> a));
        for (String lang : orEmpty(job.languagesRequired())) {
            String level = spoken.get(key(lang));
            if (level == null || !GOOD_ENOUGH_LANGUAGE.contains(level)) {
                out.add("Needs " + lang + (level == null ? "" : " (mine: " + level + ")"));
            }
        }
        if (job.minYears() > me.yearsExperience()) {
            out.add("Asks for " + job.minYears() + "+ years of experience");
        }
        return out;
    }

    // ---------- ranking ----------

    /**
     * Rank jobs best fit first. Jobs with blockers go after jobs without, whatever their score.
     * Pass includeApplied=false to see only jobs I have not applied to yet.
     */
    public List<Fit> rank(List<Job> jobs, Profile me, boolean includeApplied) {
        return jobs.stream()
                .filter(j -> includeApplied || !"applied".equalsIgnoreCase(j.status()))
                .map(j -> fit(j, me))
                .sorted(Comparator.comparing((Fit f) -> !f.blockers().isEmpty())
                        .thenComparing(Fit::score, Comparator.reverseOrder()))
                .toList();
    }

    // ---------- gaps across all jobs ----------

    /**
     * Which skills would lift my fit the most across all jobs, biggest impact first.
     * Jobs with blockers are left out, because new skills would not fix them.
     */
    public List<Gap> gaps(List<Job> jobs, Profile me, List<Skill> dictionary) {
        Map<String, Double> mine = skillLevels(me);
        Map<String, String> myLevelName = orEmpty(me.skills()).stream()
                .collect(Collectors.toMap(s -> key(s.name()), s -> s.level() == null ? "none" : s.level(), (a, b) -> a));
        Map<String, Skill> dict = orEmpty(dictionary).stream()
                .collect(Collectors.toMap(s -> key(s.id()), Function.identity(), (a, b) -> a));

        Map<String, double[]> impact = new LinkedHashMap<>();   // key -> {impact}
        Map<String, List<String>> titles = new LinkedHashMap<>();
        Map<String, String> displayName = new LinkedHashMap<>();

        for (Job job : jobs) {
            if (!blockers(job, me).isEmpty()) {
                continue;
            }
            addGaps(job, orEmpty(job.mustHave()), MUST_WEIGHT, mine, impact, titles, displayName);
            addGaps(job, orEmpty(job.niceToHave()), NICE_WEIGHT, mine, impact, titles, displayName);
        }

        return impact.entrySet().stream()
                .map(e -> {
                    String k = e.getKey();
                    Skill s = dict.get(k);
                    List<String> t = titles.get(k);
                    return new Gap(displayName.get(k), myLevelName.getOrDefault(k, "none"), round(e.getValue()[0]),
                            t.size(), t.stream().limit(5).toList(),
                            s == null ? "No project idea yet: add one to data/skills.json" : s.project(),
                            s == null ? 0 : s.days());
                })
                .sorted(Comparator.comparingDouble(Gap::impact).reversed().thenComparing(Gap::skill))
                .toList();
    }

    private static void addGaps(Job job, List<String> skills, double weight, Map<String, Double> mine,
                                Map<String, double[]> impact, Map<String, List<String>> titles,
                                Map<String, String> displayName) {
        for (String s : skills) {
            String k = key(s);
            double missing = 1.0 - mine.getOrDefault(k, 0.0);
            if (missing <= 0) {
                continue;
            }
            impact.computeIfAbsent(k, x -> new double[1])[0] += weight * missing;
            titles.computeIfAbsent(k, x -> new ArrayList<>()).add(job.title() + " (" + job.company() + ")");
            displayName.putIfAbsent(k, s);
        }
    }

    // ---------- helpers ----------

    private static Map<String, Double> skillLevels(Profile me) {
        return orEmpty(me.skills()).stream().collect(Collectors.toMap(
                s -> key(s.name()), s -> SKILL_LEVELS.getOrDefault(key(s.level()), 0.0), Double::max));
    }

    private static List<String> has(List<String> skills, Map<String, Double> mine) {
        return skills.stream().filter(s -> mine.getOrDefault(key(s), 0.0) > 0).toList();
    }

    private static List<String> lacks(List<String> skills, Map<String, Double> mine) {
        return skills.stream().filter(s -> mine.getOrDefault(key(s), 0.0) == 0).toList();
    }

    private static List<String> concat(List<String> a, List<String> b) {
        List<String> out = new ArrayList<>(a);
        out.addAll(b);
        return out;
    }

    private static <T> List<T> orEmpty(List<T> list) {
        return list == null ? List.of() : list;
    }

    private static String key(String value) {
        return value == null ? "" : value.trim().toLowerCase(Locale.ROOT);
    }

    private static double round(double value) {
        return Math.round(value * 100.0) / 100.0;
    }
}
