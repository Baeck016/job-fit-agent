package hk.jobfit;

import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

/** Web-layer tests: real controller and FitService, repositories mocked. */
@WebMvcTest(JobFitController.class)
@Import(FitService.class)
class JobFitControllerTest {

    @Autowired
    private MockMvc mvc;

    @MockitoBean
    private JobRepository jobs;

    @MockitoBean
    private ProfileRepository profiles;

    @MockitoBean
    private SkillRepository skills;

    private final Job backend = new Job("j1", "Graduate Backend", "Co", "HK", "manual", "", "graduate",
            "contract", 16000, 20000, 0, List.of("Python", "Docker"), List.of(), List.of(), "to apply");

    @BeforeEach
    void setUp() {
        when(profiles.findById("me")).thenReturn(Optional.of(new Profile("me", "Test", 0, List.of(),
                List.of(new Profile.Language("English", "native")),
                List.of(new Profile.SkillLevel("Python", "strong", "")))));
    }

    @Test
    void fitForOneJob() throws Exception {
        when(jobs.findById("j1")).thenReturn(Optional.of(backend));

        mvc.perform(get("/api/jobs/j1/fit"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.score").value(0.5))
                .andExpect(jsonPath("$.mustMissing[0]").value("Docker"));
    }

    @Test
    void gapsListMissingSkillWithProject() throws Exception {
        when(jobs.findAll()).thenReturn(List.of(backend));
        when(skills.findAll()).thenReturn(List.of(new Skill("Docker", List.of(), "Containerise a repo", 1)));

        mvc.perform(get("/api/gaps"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].skill").value("Docker"))
                .andExpect(jsonPath("$[0].project").value("Containerise a repo"));
    }

    @Test
    void rejectsBadLimit() throws Exception {
        mvc.perform(get("/api/fit").param("limit", "0")).andExpect(status().isBadRequest());
    }

    @Test
    void unknownJobIs404() throws Exception {
        when(jobs.findById("nope")).thenReturn(Optional.empty());

        mvc.perform(get("/api/jobs/nope/fit")).andExpect(status().isNotFound());
    }

    @Test
    void skillSearchEscapesInput() throws Exception {
        when(jobs.findBySkill("^\\QCI/CD\\E$")).thenReturn(List.of(backend));

        mvc.perform(get("/api/jobs").param("skill", "CI/CD"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].id").value("j1"));
    }
}
