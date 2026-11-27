export interface User {
  id: string;
  username: string;
  display_name: string;
  email?: string | null;
  currency: string;
  timezone: string;
  avatar_url?: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface UserSearchResult {
  id: string;
  username: string;
  display_name: string;
}

export interface Category {
  id: string;
  user_id: string | null;
  name: string;
  icon: string;
  color: string;
  is_default: boolean;
}

export interface Expense {
  id: string;
  user_id: string;
  category_id: string;
  category_name: string;
  category_color: string;
  amount: string;
  expense_date: string;
  description: string;
  tags: string[];
}

export interface ExpensePage {
  items: Expense[];
  total: number;
  page: number;
  page_size: number;
}

export interface Income {
  id: string;
  user_id: string;
  source: string;
  amount: string;
  income_date: string;
  description: string;
  tags: string[];
}

export interface IncomePage {
  items: Income[];
  total: number;
  page: number;
  page_size: number;
}

export interface Budget {
  id: string;
  user_id: string;
  category_id: string;
  category_name: string;
  category_color: string;
  month: string;
  limit_amount: string;
}

export interface AlertRule {
  id: string;
  user_id: string;
  category_id: string | null;
  category_name: string | null;
  threshold_percent: number;
  is_active: boolean;
}

export interface WalletSummary {
  total_income: string;
  total_expenses: string;
  wallet_balance: string;
  monthly_income: string;
  monthly_expenses: string;
  monthly_net: string;
  savings_rate_percent: number;
  max_budget_pool: string;
  allocated_budget: string;
}

export interface MonthlyCashflowItem {
  month: string;
  income: string;
  expense: string;
  net: string;
  savings_rate_percent: number;
}

export interface BudgetVsSpendItem {
  category_id: string;
  category_name: string;
  category_color: string;
  budget: string;
  spent: string;
  remaining: string;
  percent_used: number;
  status: 'ok' | 'warning' | 'exceeded';
}

export interface CategoryBreakdownItem {
  category_name: string;
  color: string;
  total: string;
  percent: number;
}

export interface TagBreakdownItem {
  tag: string;
  total: string;
  count: number;
}

export interface ComprehensiveReport {
  year: number;
  month: string;
  wallet: WalletSummary;
  monthly_cashflow: MonthlyCashflowItem[];
  budget_vs_spend: BudgetVsSpendItem[];
  category_breakdown: CategoryBreakdownItem[];
  tag_breakdown: TagBreakdownItem[];
  runway_months: number | null;
}

export interface AlertItem {
  category_id: string;
  category_name: string;
  threshold_percent: number;
  percent_used: number;
  budget: string;
  spent: string;
  severity: 'warning' | 'exceeded';
  message: string;
}

export interface SavingsContribution {
  id: string;
  goal_id: string;
  amount: string;
  contributed_on: string;
  note: string;
}

export interface SavingsGoal {
  id: string;
  user_id: string;
  name: string;
  target_amount: string;
  target_date: string | null;
  total_saved: string;
  progress_percent: number;
  contributions: SavingsContribution[];
}

export interface GroupSummary {
  id: string;
  name: string;
  created_by: string;
  member_count: number;
}

export interface GroupMember {
  user_id: string;
  username: string;
  display_name: string;
  joined_at: string;
}

export interface ExpenseSplit {
  user_id: string;
  username: string;
  share_amount: string;
  share_percent: string | null;
}

export interface SharedExpense {
  id: string;
  group_id: string;
  paid_by: string;
  paid_by_username: string;
  category_id: string;
  amount: string;
  split_type: 'equal' | 'exact' | 'percentage';
  description: string;
  expense_date: string;
  tags: string[];
  splits: ExpenseSplit[];
}

export interface Settlement {
  id: string;
  group_id: string;
  from_user: string;
  from_username: string;
  to_user: string;
  to_username: string;
  amount: string;
  settled_on: string;
}

export interface BalanceTransfer {
  from_user: string;
  from_username: string;
  to_user: string;
  to_username: string;
  amount: string;
}

export interface GroupDetail {
  id: string;
  name: string;
  created_by: string;
  members: GroupMember[];
  shared_expenses: SharedExpense[];
  settlements: Settlement[];
}
