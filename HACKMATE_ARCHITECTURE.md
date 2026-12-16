# Hackmate Architecture

## 1. Product Overview

Hackmate is a local, user-centered hackathon experience platform. It builds an internal memory graph from a participant's hackathon history, projects, collaborators, and public GitHub repositories. It then analyzes that history to produce:

- An overall hackathon rating
- A builder classification called `build`
- Ranked hackathon recommendations
- Ranked teammate recommendations

Hackmate is inspired by a Chess.com-style rating system, but the rating is based on accumulated hackathon evidence rather than head-to-head matches.

The MVP uses real public GitHub and hackathon information for selected participants, but runs locally. Real-data files, account information, and repository data must not be committed to the repository.

## 2. MVP Scope

### Included

- Local/private dashboard
- Preloaded User, Hackathon, and Project data
- User-editable profile information
- Public GitHub repository analysis
- Manually entered hackathon information from public event/project pages
- Cognee as the connected memory and retrieval layer
- Three rating agents:
  1. Basic Stats Agent
  2. Code Quality Agent
  3. Hacker Profile Agent
- One Recommendation Agent
- Rating, build classification, and recommendation outputs

### Not included in the MVP

- Private GitHub repository access
- GitHub authentication or OAuth
- Automatic hackathon-page scraping
- Public user profiles
- Public deployment
- Entire integration as a required input

Entire may be added later as an optional source of coding-session and checkpoint context.

## 3. User Experience

Users do not see or directly manipulate the internal cards or Cognee graph. They interact with a normal dashboard.

The main dashboard displays only:

- Overall rating
- Builder classification (`build`)
- Ranked hackathon recommendations
- Ranked teammate recommendations

The dashboard shows the latest saved rating and build when the profile loads. An optional Analyze/Refresh action reruns the analysis.

When Analyze is selected:

1. The Basic Stats Agent runs.
2. The Code Quality Agent runs.
3. The Hacker Profile Agent runs.
4. Their outputs are saved and combined into the rating.
5. The Recommendation Agent runs using the latest available graph data and analysis results.
6. The dashboard displays the updated rating, build, and recommendations.

## 4. Internal Memory Model

The cards are internal structured memory objects. They are not the user interface.

The core entities are:

- `User`
- `Hackathon`
- `Project`

Each entity is stored separately, and relationships connect them in Cognee.

### User relationships

```text
User -> attended -> Hackathon
User -> built -> Project
Project -> built_by -> User
Project -> built_with -> User
```

### Hackathon relationships

```text
Hackathon -> included -> Project
Project -> submitted_to -> Hackathon
```

### Project relationships

```text
Project -> built_by -> User
Project -> built_with -> User
Project -> submitted_to -> Hackathon
Project -> uses -> Tool
Project -> answered -> Prompt
```

Relationships should be traversable in both directions. For example:

```text
Maya -> built -> Veil
Veil -> built_by -> Maya
```

## 5. Card Data Model

### User Card

The User Card stores persistent user information and aggregate analysis results.

```jsonc
{
  "id": "string",
  "name": "string",
  "profile": "string",
  "rating": 0,
  "goals": ["string"],
  "skills": ["string"],
  "build": null,
  "interests": ["string"],
  "experience": "string",
  "student_status": "string",
  "work_experience": "string",
  "basic_stats_score": 0,
  "code_quality_score": 0,
  "growth_score": 50,
  "previous_code_quality_score": null,
  "hackathons_completed": 0
}
```

Field rules:

- `rating` is `0` before the user has completed their first project.
- `build` is `null` before the first completed project.
- `build` is one primary classification and may change as new projects are added.
- `growth_score` starts at `50` for the first project because there is no previous project to compare against.
- The User Card stores the aggregate scores that directly contribute to rating.
- Individual sub-scores are stored on Project and Hackathon entities rather than duplicated on the User Card.

### Hackathon Card

```jsonc
{
  "id": "string",
  "name": "string",
  "theme": "string",
  "location": "string",
  "prompts": ["string"],
  "event_size": 0,
  "event_type": "local | university | major | national",
  "event_reputation_score": 0,
  "participant_count_score": 0,
  "event_strength_score": 0
}
```

Field rules:

- `event_size` is `0` when unknown.
- Event reputation begins with a category:
  - `local`
  - `university`
  - `major`
  - `national`
- The system may infer or adjust reputation using available event information.
- Event Strength combines reputation and participant count:

```text
Event Strength = Event Reputation * 0.60
               + Participant Count * 0.40
```

### Project Card

```jsonc
{
  "id": "string",
  "name": "string",
  "idea": "string",
  "github_url": "string",
  "tools": ["string"],
  "result": "1st | 2nd | 3rd | top_5 | top_10 | no_placement | did_not_finish",
  "placement": null,
  "prompt_answered": "string",
  "collaborators": ["user_id"],
  "code_quality": {
    "security": 0,
    "organization": 0,
    "completeness": 0,
    "technical_complexity": 0,
    "testing": 0,
    "documentation": 0,
    "score": 0
  }
}
```

Rules:

- `collaborators` is an empty array for a solo project.
- Only public GitHub repositories are analyzed in the MVP.
- The Project Card stores project-level Code Quality sub-scores.
- If multiple projects exist at the same hackathon, only the highest-scoring project contributes to the user's rating for that event.

## 6. Rating System

The rating starts at `0` and updates automatically after each project analysis.

### Project outcomes

```text
1st Place       = 100 outcome points
2nd Place       = 90 outcome points
3rd Place       = 80 outcome points
Top 5           = 70 outcome points
Top 10          = 60 outcome points
No Placement    = 40 outcome points
Did Not Finish  = 0 outcome points
```

### Basic Stats score

The Basic Stats Agent analyzes the user's full history as one combined set of statistics.

```text
Basic Stats Score = Outcomes * 0.50
                  + Event Strength * 0.20
                  + Consistency * 0.15
                  + Experience * 0.15
```

The Basic Stats Agent considers:

- Outcomes and placements
- Event reputation
- Participant count
- Whether the user completed a project at each event
- Total hackathon history
- Collaborators and project participation

Consistency is based on whether the user completes and submits a project at each hackathon they attend.

### Code Quality score

The Code Quality Agent analyzes each project independently and then aggregates project-level results for the user.

```text
Code Quality Score = Security * 0.25
                   + Organization * 0.20
                   + Completeness * 0.20
                   + Technical Complexity * 0.20
                   + Testing * 0.10
                   + Documentation * 0.05
```

The Code Quality Agent uses public GitHub repositories and Snyk results when available. Snyk is treated as a security signal, not as the complete Code Quality score.

### Growth score

Growth is based only on improvement in Code Quality over time.

```text
Growth = Current Code Quality Score - Previous Code Quality Score
```

The first project receives a neutral Growth score of `50` because there is no previous project to compare against.

The system stores the latest and previous Code Quality scores so Growth can be recalculated.

### Overall project/user score

The three rating agents work independently. Their outputs are combined afterward.

```text
Overall Score = Basic Stats * 0.45
              + Code Quality * 0.35
              + Growth * 0.20
```

The Hacker Profile Agent's `build` classification does not contribute to the rating.

### Rating gain and experience caps

The rating gain from a project is based directly on the Overall Score:

```text
Project Rating Gain = Overall Score
```

Therefore, one project can contribute at most `100` rating points.

The rating is cumulative across hackathons, but only the highest-scoring project from each hackathon counts.

Experience-based rating caps:

```text
1 hackathon → maximum rating: 100
2 hackathons → maximum rating: 200
3 hackathons → maximum rating: 300
4 hackathons → maximum rating: 450
5 hackathons → maximum rating: 600
6+ hackathons → no experience-based ceiling
```

The displayed rating is rounded to a whole number. Decimal values may be stored internally.

## 7. Builder Classifications

The Hacker Profile Agent selects one primary `build` after the user's first completed project. The classification can change as the user adds projects. All projects are analyzed equally.

Supported classifications:

- `Technical Builder`
- `Innovator`
- `Product Builder`
- `Specialist`
- `Polymath`
- `Impact Builder`

The build has predefined display text. The agent selects the category; it does not generate a new explanation each time.

Example:

```text
build: Technical Builder

display text:
Technical Builders focus on engineering depth, system design,
and technically challenging implementations.
```

## 8. Agent System

All agents can query the entire Cognee graph, but each has a different analytical responsibility. The agents work independently and their results are combined afterward.

### 8.1 Basic Stats Agent

Purpose: calculate the user's objective hackathon-history score.

Inputs:

- All hackathons attended
- All projects submitted
- Project outcomes
- Event reputation
- Participant counts
- Completion status
- Collaborator relationships

Outputs:

```json
{
  "basic_stats_score": 0,
  "subscores": {
    "outcomes": 0,
    "event_strength": 0,
    "consistency": 0,
    "experience": 0
  }
}
```

The agent writes the aggregate `basic_stats_score` to the User Card and keeps event/project sub-scores on their source entities.

### 8.2 Code Quality Agent

Purpose: evaluate each public GitHub project and aggregate the results for the user.

Inputs:

- Public GitHub repository URL
- Repository structure
- Languages and tools
- README and documentation
- Tests
- Commit history
- Completeness indicators
- Technical complexity indicators
- Snyk security findings, when available

Outputs:

```json
{
  "project_scores": [
    {
      "project_id": "string",
      "security": 0,
      "organization": 0,
      "completeness": 0,
      "technical_complexity": 0,
      "testing": 0,
      "documentation": 0,
      "score": 0
    }
  ],
  "code_quality_score": 0,
  "previous_code_quality_score": null,
  "growth_score": 50
}
```

The agent writes project-level sub-scores to Project Cards and aggregate scores to the User Card.

### 8.3 Hacker Profile Agent

Purpose: classify the user as one of the supported builder types.

Inputs:

- All User, Hackathon, and Project entities
- Tools used across projects
- Project themes and ideas
- Domains and interests
- Project patterns

Outputs:

```json
{
  "build": "Technical Builder"
}
```

The agent analyzes all projects equally. It writes the selected build to the User Card. The build is descriptive and does not affect rating.

### 8.4 Recommendation Agent

Purpose: rank suitable hackathons and teammates already stored in Cognee.

Inputs:

- User rating
- Build classification
- Skills
- Interests
- Goals
- Experience
- Project history
- Existing hackathon cards
- Existing user/collaborator cards
- Current outputs from the other agents when available

The Recommendation Agent may run independently and does not need to wait for the other agents. When Analyze is explicitly run, it runs after the three rating agents have completed.

Outputs:

```json
{
  "hackathon_recommendations": ["hackathon_id"],
  "teammate_recommendations": ["user_id"]
}
```

Recommendations are ranked and do not require explanations in the MVP.

## 9. Recommendation Matching

The Recommendation Agent only recommends hackathons and teammates already stored in Cognee.

Hackathon matching should consider:

- User interests
- User goals
- Existing skills
- Desired skill growth
- Build classification
- Experience level
- Hackathon theme
- Event reputation
- Event size
- Location

Teammate matching should consider:

- Complementary skills
- Shared interests
- Compatible experience levels
- Project categories
- Previous collaboration history
- Existing team relationships

The MVP may use deterministic matching factors internally, while the Recommendation Agent converts the results into a ranked list.

## 10. Cognee Role

Cognee is the connected memory and retrieval layer. It is not merely a search function and it is not the dashboard.

```text
Cards and public data
        ↓
Cognee entities and relationships
        ↓
Agent queries and retrieval
        ↓
Agent scores and classifications
        ↓
Dashboard output
```

The agents can query the entire graph. Example queries include:

- Find all hackathons attended by Shivaji.
- Find all projects built by Maya.
- Find all collaborators who worked with Shivaji.
- Find all projects using computer vision.
- Find previous Code Quality scores for a user.
- Find hackathons matching a user's interests and experience.

The cards are the structured representation of facts. Cognee connects those facts and makes them retrievable by meaning and relationship.

## 11. Data Privacy and Local Data Handling

The MVP runs on localhost and is private/local-only.

Real participant and public GitHub data must be kept out of version control.

Recommended local-only files/directories:

```text
data/private/
data/real_users/
data/real_projects/
```

These paths must be included in `.gitignore`.

Do not commit:

- Real participant data
- GitHub tokens
- Account credentials
- Private notes
- Raw repository archives
- Personal contact information

The MVP may use public information without formal opt-in because it is a private localhost prototype. Any future public deployment should require consent before displaying ratings or inferred builder classifications.

## 12. Suggested Demo Flow

1. Load a real local user profile.
2. Display the latest saved rating and build.
3. Click Analyze.
4. Basic Stats Agent queries the user's complete history.
5. Code Quality Agent analyzes public repositories and Snyk results.
6. Hacker Profile Agent selects the user's build.
7. The system calculates Basic Stats, Code Quality, Growth, Overall Score, and Rating Gain.
8. The User Card is updated.
9. Recommendation Agent ranks hackathons and teammates already in the graph.
10. Dashboard displays the new rating, build, and recommendations.

## 13. MVP Success Criteria

The MVP is successful if the team can load a real local user and produce a result that demonstrates:

- The graph connects the user to multiple hackathons and projects.
- Projects connect the user to real collaborators.
- The Code Quality Agent analyzes a public GitHub repository.
- Basic Stats reflects outcomes and event strength.
- Growth uses the previous Code Quality score when available.
- Rating starts at zero before the first completed project.
- A single hackathon contributes no more than 100 rating points.
- The build is selected from the six fixed classifications.
- Hackmate recommends stored hackathons and teammates.
- No private real-data files are committed to GitHub.
