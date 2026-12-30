# PHP checklist

## Reference

The PHP manual (https://www.php.net/manual/en/), PSR-12 (https://www.php-fig.org/psr/psr-12/) for style. Cite the php.net function page. HTML output also follows `web.md`.

## Check

```bash
php -l file.php                    # syntax only
php -S 127.0.0.1:8000 -t <dir>     # built-in dev server, then open the page
```

PHP is not installed here (`apt install php-cli`); without it, say the code was reviewed by reading only. Static analysis when the project has it: PHPStan or Psalm.

## Critical

- **SQL injection:** queries built by concatenating input. Use PDO prepared statements: bound parameters need no quoting and cannot inject, but any part of the query still built from raw input can.
- **XSS:** request data echoed without escaping. Escape on output with `htmlspecialchars()`, which converts `& " ' < >` (the single quote with `ENT_QUOTES`, set by default) and nothing else.
- **Passwords:** stored as plain text, `md5` or `sha1`. Use `password_hash()` / `password_verify()`.
- `eval`, `include`/`require` with a path from input; `exec`/`shell_exec`/`system` with input not escaped (`escapeshellarg`).
- Secrets in committed config files; load them from the environment.

## Warnings

- Query params, cookies, headers or upload metadata used without validation.
- State-changing requests without CSRF protection; the session ID not regenerated after login (`session_regenerate_id`).
- `==` where `===` is meant (loose comparison converts types).
- Errors hidden with `@` or functions returning `false`/`null` as an unchecked error channel.

## Suggestions

- `declare(strict_types=1);`, scalar parameter and return types, typed properties in new code.
- `use` statements for referenced classes; PSR-12 formatting.
- Logic separated from HTML templates: validate input into a DTO before it reaches the logic.

## Known bad patterns

```php
$db->query("SELECT * FROM users WHERE id = " . $_GET['id']);   // BAD
$st = $db->prepare("SELECT * FROM users WHERE id = ?");         // GOOD
$st->execute([$_GET['id']]);

echo $_GET['name'];                                             // BAD: XSS
echo htmlspecialchars($_GET['name']);                           // GOOD
```
