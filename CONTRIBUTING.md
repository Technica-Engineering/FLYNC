# Contributing

### Commit Message Guidelines

This project uses [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) to structure commit messages. This helps understand the nature of changes in the project and automate the release process later by using [Semantic Release GitLab CI component.](https://gitlab.com/to-be-continuous/semantic-release)

This convention will be enforced by pre-commit hook (see [Git hooks](#git-hooks) section).

We will be based on the [Angular convention](https://github.com/angular/angular/blob/22b96b9/CONTRIBUTING.md#-commit-message-guidelines), which is as follows:

```txt
<type>(<scope>): <short summary> [<linked ticket>]
  |       |             |               |
  │       │             |               └─⫸ Linked Jira ticket ID (optional)
  │       │             │
  │       │             └─⫸ Summary in present tense. Not capitalized. No period at the end.
  │       │
  │       └─⫸ Commit Scope (optional): a noun describing a section of the codebase
  │
  └─⫸ Commit Type: build|ci|docs|feat|fix|perf|refactor|test|chore
```

The commit types are described as follows:

- `build`: Changes that affect the build system or external dependencies
- `ci`: Changes to our CI configuration files and scripts
- `docs`: Documentation only changes
- `feat`: A new feature
- `fix`: A bug fix
- `perf`: A code change that improves performance
- `refactor`: A code change that neither fixes a bug nor adds a feature
- `test`: Adding missing tests or correcting existing tests
- `chore`: If none of the above apply, use `chore` to describe the change

### Branching and Merging Guidelines

- The main branch is `develop` and it is protected. All changes should be made in a separate branch and then merged into `develop` using a merge request.

- We highly recommend that branches stay short-lived (no longer than 3 days) and are merged back into `develop` as soon as possible.

- When creating a new branch, use the following naming convention:

  - For new features: `feat/<description>`
  - For fixes: `fix/<description>`
  - For documentation changes: `docs/<description>`
  - For refactoring: `refactor/<description>`
  - For other changes: `chore/<description>`

- `<description>` should be all lowercase and use underscores `_` as separator instead of space

- When you start working on a task, create a draft merge request to keep the team informed of your progress.

- **Before requesting a review, make sure that**:

  - Your code is ready for review (organized, tested, no TODOs, etc.)
  - You are up to date with the latest changes in `develop` (rebase your branch if necessary)
  - All quality checks and tests pass.

- Make sure that your commits within the branch are grouped logically and follow the commit message guidelines described above.

- When creating a merge request, we highly recommend that you provide a concise description of the changes you made:

  - A summary of the changes
  - The motivation behind the changes
  - Any relevant links (e.g., Jira tickets, related merge requests)
  - Any known issues or limitations

- We are enforcing a "Squash and Merge + Merge-Commit" strategy for all merge requests. This means that all commits in the branch will be squashed into a single commit when merging into `develop` and there will be no additional merge commit. **Make sure that the merge request title follows the commit message guidelines described above**.

- If you ever needed to create a branch/merge request to experiment with some things, make sure to **close the merge request** and **delete the associated branch** once done. MRs/Branches that don't receive any activity in 1 week will be automatically closed/removed.

### Code Style Guidelines

In order to maintain consistent and readable code, this project adheres to certain code style guidelines. Please follow these guidelines when contributing to the project.

#### Git hooks

In order to make sure that everyone aheres with the Code Style and Conventional Commits guidelines - we have implemented pre-commit hook so that whenever a contributor wants to commit the code - it gets checked in following ways:
1. Ensuring correct end of the file
2. Ensuring absence of trailing whitespace
3. Ensuring code formatting with Black formatter
4. Ensuring that commit message is in accordance with Conventional Commits guidelines

**Set up**

In order to set up Git hooks - please use pre-commit tool that is included in project's dependencies (dev group), so make sure it's installed in your Python environment.

Next you need to apply these hooks so that your local Git instance knows what and how to execute. To do that - please use the following command:

```bash
poetry run pre-commit install --install-hooks
```

After you've done this - you should all set up and see the provided checks when you make next commit.

#### Linter

To ensure a consistent code style and eliminate common bugs across the repository, a lint CI job runs the [flake8](https://flake8.pycqa.org/en/latest/#) tool. It checks the code base for existing issues, displays the results in the pipeline console, and provides an HTML report as an artifact.

#### Formatter

To guarantee consistent code formatting that follows PEP 8 conventions, a format CI job uses the [Black](https://black.readthedocs.io/en/stable/) formatter in diff mode. The job streams any formatting issues to the pipeline console and stores the diffs in a separate file included in the job’s artifacts.

#### Integration tests

There are examples of FLYNC workspaces in the repository. To keep the examples consistent with the latest FLYNC model, an **examples_validation** job runs in the pipeline. This job instantiates the entire FLYNC model for each example and validates it. The job is allowed to fail so developers are not blocked by it; however, a failure indicates that the project is not ready for release.
