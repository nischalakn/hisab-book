# Database Schema Documentation

Hisab Book uses **Supabase-hosted PostgreSQL** with **SQLAlchemy 2.x** and **Alembic** migrations. Authentication is handled via a dedicated `login` table (bcrypt-hashed passwords + JWT) rather than Supabase Auth.

## Entity-Relationship Diagram

```mermaid
erDiagram
    login ||--|| user_profile : "has profile"
    login ||--o{ category : "owns custom"
    login ||--o{ expense : "records"
    login ||--o{ budget : "sets"
    login ||--o{ alert_rule : "configures"
    login ||--o{ savings_goal : "tracks"
    login ||--o{ expense_group : "creates"
    login ||--o{ group_member : "joins"
    login ||--o{ shared_expense : "pays"
    login ||--o{ expense_split : "owes"
    login ||--o{ settlement : "sends/receives"

    category ||--o{ expense : "categorizes"
    category ||--o{ budget : "limits"
    category ||--o{ alert_rule : "scopes"
    category ||--o{ shared_expense : "categorizes"

    savings_goal ||--o{ savings_contribution : "receives"

    expense_group ||--o{ group_member : "contains"
    expense_group ||--o{ shared_expense : "tracks"
    expense_group ||--o{ settlement : "settles"

    shared_expense ||--o{ expense_split : "divided into"
```

---

## Tables

### 1. `login`
Stores authentication credentials only (isolated from profile metadata).

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK, default `gen_random_uuid()` | Unique user identifier |
| `username` | `VARCHAR(64)` | NOT NULL, UNIQUE, indexed | Login handle |
| `password_hash` | `VARCHAR(255)` | NOT NULL | Bcrypt password hash |
| `is_active` | `BOOLEAN` | NOT NULL, default `true` | Account active flag |
| `last_login_at` | `TIMESTAMPTZ` | NULL | Last successful login timestamp |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL, default `NOW()` | Last update timestamp |

### 2. `user_profile`
1:1 user display and localization preferences.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `user_id` | `UUID` | PK, FK → `login.id` (`CASCADE`) | Links 1:1 to `login` |
| `display_name` | `VARCHAR(120)` | NOT NULL | User display name |
| `email` | `VARCHAR(255)` | NULL, UNIQUE, indexed | Contact email |
| `currency` | `VARCHAR(10)` | NOT NULL, default `'INR'` | Preferred currency code |
| `timezone` | `VARCHAR(64)` | NOT NULL, default `'Asia/Kolkata'` | User timezone |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `NOW()` | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL, default `NOW()` | Last update timestamp |

### 3. `category`
System default (`user_id IS NULL`) and user-defined expense categories.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Category identifier |
| `user_id` | `UUID` | NULL, FK → `login.id` (`CASCADE`), indexed | Owner (`NULL` = system default) |
| `name` | `VARCHAR(80)` | NOT NULL, `UNIQUE(user_id, name)`, partial unique on `name WHERE user_id IS NULL` | Category name |
| `icon` | `VARCHAR(50)` | NOT NULL, default `'category'` | Material icon identifier |
| `color` | `VARCHAR(20)` | NOT NULL, default `'#64748b'` | Hex color for charts/badges |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

### 4. `expense`
Personal expense entries.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Expense identifier |
| `user_id` | `UUID` | NOT NULL, FK → `login.id` (`CASCADE`) | Expense owner |
| `category_id` | `UUID` | NOT NULL, FK → `category.id` (`RESTRICT`) | Category reference |
| `amount` | `NUMERIC(12,2)` | NOT NULL, `CHECK (amount > 0)` | Expense amount |
| `expense_date` | `DATE` | NOT NULL | Date of expense |
| `description` | `VARCHAR(500)` | NOT NULL, default `''` | Optional note |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

Indexes: `ix_expense_user_date(user_id, expense_date)`, `ix_expense_user_category(user_id, category_id)`.

### 5. `budget`
Monthly spending limits per user and category.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Budget identifier |
| `user_id` | `UUID` | NOT NULL, FK → `login.id` (`CASCADE`) | Budget owner |
| `category_id` | `UUID` | NOT NULL, FK → `category.id` (`CASCADE`) | Target category |
| `month` | `DATE` | NOT NULL | First day of month (`YYYY-MM-01`) |
| `limit_amount` | `NUMERIC(12,2)` | NOT NULL, `CHECK (limit_amount > 0)` | Monthly spending cap |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

Constraints/Indexes: `UNIQUE(user_id, category_id, month)`, `ix_budget_user_month(user_id, month)`.

### 6. `alert_rule`
Custom budget threshold alerts (`90` = 90% spent / 10% left; `100` = exceeded).

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Rule identifier |
| `user_id` | `UUID` | NOT NULL, FK → `login.id` (`CASCADE`), indexed | Rule owner |
| `category_id` | `UUID` | NULL, FK → `category.id` (`CASCADE`) | Specific category or `NULL` for all |
| `threshold_percent` | `INTEGER` | NOT NULL, `CHECK (1..200)` | Trigger percentage |
| `is_active` | `BOOLEAN` | NOT NULL, default `true` | Enable/disable flag |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

### 7. `savings_goal`
User savings targets.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Goal identifier |
| `user_id` | `UUID` | NOT NULL, FK → `login.id` (`CASCADE`), indexed | Goal owner |
| `name` | `VARCHAR(120)` | NOT NULL | Goal title |
| `target_amount` | `NUMERIC(12,2)` | NOT NULL, `CHECK (target_amount > 0)` | Target savings amount |
| `target_date` | `DATE` | NULL | Optional target completion date |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

### 8. `savings_contribution`
Individual deposits toward a `savings_goal`.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Contribution identifier |
| `goal_id` | `UUID` | NOT NULL, FK → `savings_goal.id` (`CASCADE`), indexed | Parent savings goal |
| `amount` | `NUMERIC(12,2)` | NOT NULL, `CHECK (amount > 0)` | Deposit amount |
| `contributed_on` | `DATE` | NOT NULL | Deposit date |
| `note` | `VARCHAR(255)` | NOT NULL, default `''` | Optional note |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

### 9. `expense_group`
Shared expense groups.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Group identifier |
| `name` | `VARCHAR(120)` | NOT NULL | Group name |
| `created_by` | `UUID` | NOT NULL, FK → `login.id` (`CASCADE`) | Group creator |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

### 10. `group_member`
Join table mapping users to `expense_group`.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Membership identifier |
| `group_id` | `UUID` | NOT NULL, FK → `expense_group.id` (`CASCADE`) | Group reference |
| `user_id` | `UUID` | NOT NULL, FK → `login.id` (`CASCADE`), indexed | Member user |
| `joined_at` | `TIMESTAMPTZ` | NOT NULL, default `NOW()` | Join timestamp |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

Constraints: `UNIQUE(group_id, user_id)`.

### 11. `shared_expense`
Group expenses paid by a member and split across members.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Shared expense identifier |
| `group_id` | `UUID` | NOT NULL, FK → `expense_group.id` (`CASCADE`) | Group reference |
| `paid_by` | `UUID` | NOT NULL, FK → `login.id` (`CASCADE`) | Payer user |
| `category_id` | `UUID` | NOT NULL, FK → `category.id` (`RESTRICT`) | Category reference |
| `amount` | `NUMERIC(12,2)` | NOT NULL, `CHECK (amount > 0)` | Total expense amount |
| `split_type` | `VARCHAR(20)` | NOT NULL, `CHECK IN ('equal','exact','percentage')` | Split strategy |
| `description` | `VARCHAR(500)` | NOT NULL, default `''` | Expense description |
| `expense_date` | `DATE` | NOT NULL | Expense date |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

Index: `ix_shared_expense_group_date(group_id, expense_date)`.

### 12. `expense_split`
Per-member owed share for a `shared_expense`.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Split row identifier |
| `shared_expense_id` | `UUID` | NOT NULL, FK → `shared_expense.id` (`CASCADE`) | Parent shared expense |
| `user_id` | `UUID` | NOT NULL, FK → `login.id` (`CASCADE`) | Member owing this share |
| `share_amount` | `NUMERIC(12,2)` | NOT NULL, `CHECK (share_amount >= 0)` | Resolved share amount |
| `share_percent` | `NUMERIC(5,2)` | NULL, `CHECK (0..100)` | Percentage if `split_type='percentage'` |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

Constraints: `UNIQUE(shared_expense_id, user_id)`.

### 13. `settlement`
Recorded payments between group members to settle debts.

| Column | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Settlement identifier |
| `group_id` | `UUID` | NOT NULL, FK → `expense_group.id` (`CASCADE`), indexed | Group reference |
| `from_user` | `UUID` | NOT NULL, FK → `login.id` (`CASCADE`) | Payer |
| `to_user` | `UUID` | NOT NULL, FK → `login.id` (`CASCADE`) | Recipient |
| `amount` | `NUMERIC(12,2)` | NOT NULL, `CHECK (amount > 0)` | Settlement amount |
| `settled_on` | `DATE` | NOT NULL | Settlement date |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

Constraints: `CHECK (from_user <> to_user)`.
