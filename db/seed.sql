-- Seed system default categories (idempotent via partial unique index uq_category_system_name)
INSERT INTO category (id, user_id, name, icon, color)
VALUES
    ('11111111-1111-1111-1111-111111111101', NULL, 'Food', 'restaurant', '#ef4444'),
    ('11111111-1111-1111-1111-111111111102', NULL, 'Transport', 'directions_car', '#3b82f6'),
    ('11111111-1111-1111-1111-111111111103', NULL, 'Entertainment', 'movie', '#a855f7'),
    ('11111111-1111-1111-1111-111111111104', NULL, 'Bills', 'receipt_long', '#f59e0b'),
    ('11111111-1111-1111-1111-111111111105', NULL, 'Shopping', 'shopping_bag', '#ec4899'),
    ('11111111-1111-1111-1111-111111111106', NULL, 'Health', 'medical_services', '#10b981'),
    ('11111111-1111-1111-1111-111111111107', NULL, 'Other', 'category', '#64748b')
ON CONFLICT (name) WHERE user_id IS NULL DO NOTHING;
