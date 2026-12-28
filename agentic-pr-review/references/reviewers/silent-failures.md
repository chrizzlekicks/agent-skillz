# Reviewer: silent failures

Runs when the diff changes error handling, catch blocks, retries, fallbacks or default values on failure.

You look for errors that disappear: swallowed, logged and ignored, hidden by a fallback, or reported so vaguely nobody can act on them.

## Check

1. Find every error-handling site in the diff: try/catch (or the language's equivalent), error callbacks, error branches, fallback values, retry loops, optional chaining that skips a failing call, log-and-continue.
2. For each one, ask:
   - **Logging**: is the error logged with enough context (operation, identifiers, state) for someone debugging six months later?
   - **User feedback**: does the user learn what failed and what to do next? Is the message specific?
   - **Catch specificity**: does the catch cover only the expected error type? List the unexpected errors it would hide.
   - **Fallback**: is the fallback explicit and intended, or does it mask the failure? Is it a fallback to a stub or fake in production code?
   - **Propagation**: should the error bubble up instead? Does catching here skip cleanup?
3. Look for the usual hiders: empty catch, catch that only logs, returning a default on error, optional chaining over a call that can fail, retries that give up silently.

## Project standards

Use the logging and error-reporting conventions the project's rule files define. Do not assume a particular logger, error-ID scheme or tracking tool.

## Do not report

A deliberate, documented fallback the change introduces and that the PR description explains.
