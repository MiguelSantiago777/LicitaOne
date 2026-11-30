import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import {
  ArrowLeft,
  ArrowUpRight,
  Bell,
  BookOpen,
  Building2,
  CalendarClock,
  ChartColumn,
  ChevronDown,
  ChevronRight,
  CircleAlert,
  CircleCheck,
  CircleHelp,
  CirclePlay,
  Clock,
  Columns3,
  Copy,
  Download,
  Ellipsis,
  FileSignature,
  FileSpreadsheet,
  FileText,
  Handshake,
  Hourglass,
  Landmark,
  LayoutDashboard,
  List,
  ListChecks,
  ListFilter,
  LogOut,
  Mail,
  Menu,
  Package,
  Paperclip,
  PiggyBank,
  Receipt,
  RefreshCw,
  Plus,
  ScrollText,
  Search,
  Settings,
  SquareKanban,
  Sparkles,
  Star,
  Trash2,
  TrendingDown,
  TrendingUp,
  Truck,
  TriangleAlert,
  Undo2,
  Upload,
  Wallet,
  X,
  type IconNode,
} from 'lucide';

/** Ícones Lucide (ISC). Sempre decorativos: o nome acessível vem do texto ou do aria-label do botão. */
const ICONS: Record<string, IconNode> = {
  'arrow-left': ArrowLeft,
  'arrow-up-right': ArrowUpRight,
  bell: Bell,
  book: BookOpen,
  building: Building2,
  'calendar-clock': CalendarClock,
  chart: ChartColumn,
  'chevron-down': ChevronDown,
  'chevron-right': ChevronRight,
  'circle-alert': CircleAlert,
  'circle-check': CircleCheck,
  help: CircleHelp,
  play: CirclePlay,
  clock: Clock,
  columns: Columns3,
  copy: Copy,
  download: Download,
  more: Ellipsis,
  signature: FileSignature,
  spreadsheet: FileSpreadsheet,
  tenders: FileText,
  handshake: Handshake,
  hourglass: Hourglass,
  landmark: Landmark,
  dashboard: LayoutDashboard,
  list: List,
  tasks: ListChecks,
  filter: ListFilter,
  logout: LogOut,
  mail: Mail,
  menu: Menu,
  package: Package,
  paperclip: Paperclip,
  piggy: PiggyBank,
  plus: Plus,
  proposals: Receipt,
  records: ScrollText,
  refresh: RefreshCw,
  search: Search,
  settings: Settings,
  deals: SquareKanban,
  sparkles: Sparkles,
  star: Star,
  trash: Trash2,
  trend: TrendingUp,
  'trend-down': TrendingDown,
  truck: Truck,
  undo: Undo2,
  alert: TriangleAlert,
  imports: Upload,
  wallet: Wallet,
  x: X,
};

@Component({
  selector: 'app-icon',
  template: `
    <svg
      viewBox="0 0 24 24"
      [attr.width]="size()"
      [attr.height]="size()"
      [attr.stroke-width]="stroke()"
      aria-hidden="true"
      focusable="false"
    >
      @for (node of nodes(); track $index) {
        @switch (node[0]) {
          @case ('path') {
            <svg:path [attr.d]="node[1]['d']" />
          }
          @case ('circle') {
            <svg:circle
              [attr.cx]="node[1]['cx']"
              [attr.cy]="node[1]['cy']"
              [attr.r]="node[1]['r']"
            />
          }
          @case ('rect') {
            <svg:rect
              [attr.x]="node[1]['x']"
              [attr.y]="node[1]['y']"
              [attr.width]="node[1]['width']"
              [attr.height]="node[1]['height']"
              [attr.rx]="node[1]['rx']"
              [attr.ry]="node[1]['ry']"
            />
          }
          @case ('line') {
            <svg:line
              [attr.x1]="node[1]['x1']"
              [attr.y1]="node[1]['y1']"
              [attr.x2]="node[1]['x2']"
              [attr.y2]="node[1]['y2']"
            />
          }
          @case ('polyline') {
            <svg:polyline [attr.points]="node[1]['points']" />
          }
          @case ('polygon') {
            <svg:polygon [attr.points]="node[1]['points']" />
          }
          @case ('ellipse') {
            <svg:ellipse
              [attr.cx]="node[1]['cx']"
              [attr.cy]="node[1]['cy']"
              [attr.rx]="node[1]['rx']"
              [attr.ry]="node[1]['ry']"
            />
          }
        }
      }
    </svg>
  `,
  styles: `
    :host {
      display: inline-flex;
      flex: none;
    }
    svg {
      fill: none;
      stroke: currentColor;
      stroke-linecap: round;
      stroke-linejoin: round;
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Icon {
  readonly name = input.required<string>();
  readonly size = input(18);
  readonly stroke = input(1.75);
  protected readonly nodes = computed(() => ICONS[this.name()] ?? []);
}
