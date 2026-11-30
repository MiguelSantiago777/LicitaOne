import { HttpClient } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { Icon } from '../../shared/ui/icon';

export interface Manual {
  id: string;
  /** Grupo em que o vídeo aparece na tela (ex.: "Comece por aqui", "Cadastros"). */
  section: string;
  title: string;
  description: string;
  seconds: number;
}

/** Vídeos, capas e o índice ficam em public/videos/manuais (gerados por midia/video/make_manuais.py). */
export const MANUALS_BASE = '/videos/manuais';

export function duration(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return m ? `${m} min${s ? ` ${String(s).padStart(2, '0')} s` : ''}` : `${s} s`;
}

/** Manuais em vídeo: cada parte do sistema explicada com as telas de verdade, para ver quando quiser. */
@Component({
  selector: 'app-manuals-page',
  imports: [Icon],
  template: `
    <div class="page-head">
      <div>
        <h1>Manuais</h1>
        <p class="sub">
          Vídeos curtos mostrando como usar cada parte do LicitaOne. Comece pelas boas-vindas e siga
          na ordem, ou vá direto ao assunto.
        </p>
      </div>
    </div>

    @if (error()) {
      <p class="alert" role="alert">Não foi possível carregar os manuais agora.</p>
    }

    @if (current(); as m) {
      <section class="card player" aria-labelledby="manual-atual">
        <video
          [src]="video(m)"
          [poster]="poster(m)"
          controls
          preload="metadata"
          playsinline
          [attr.aria-label]="'Vídeo: ' + m.title"
        ></video>
        <div class="player-info">
          <span class="eyebrow">{{ m.section }}</span>
          <h2 id="manual-atual">{{ position(m) }}. {{ m.title }}</h2>
          <p class="cell-sub">{{ m.description }}</p>
          <p class="time"><app-icon name="clock" [size]="14" />{{ length(m) }}</p>
          @if (next(); as n) {
            <button type="button" class="btn next" (click)="select(n)">
              Próximo: {{ n.title }} <app-icon name="chevron-right" [size]="16" />
            </button>
          }
        </div>
      </section>
    }

    @for (group of sections(); track group.name) {
      <section class="group" [attr.aria-labelledby]="'grupo-' + $index">
        <h2 class="group-title" [id]="'grupo-' + $index">
          {{ group.name }} <span class="count">{{ group.items.length }}</span>
        </h2>
        <ol class="grid">
          @for (m of group.items; track m.id) {
            <li>
              <button
                type="button"
                class="card item"
                [class.active]="m.id === current()?.id"
                [attr.aria-current]="m.id === current()?.id ? 'true' : null"
                (click)="select(m)"
              >
                <span class="thumb">
                  <img [src]="poster(m)" alt="" loading="lazy" />
                  <span class="play"><app-icon name="play" [size]="28" /></span>
                </span>
                <span class="item-text">
                  <strong>{{ position(m) }}. {{ m.title }}</strong>
                  <span class="cell-sub">{{ m.description }}</span>
                  <span class="time"><app-icon name="clock" [size]="14" />{{ length(m) }}</span>
                </span>
              </button>
            </li>
          }
        </ol>
      </section>
    }
  `,
  styles: `
    .player {
      display: grid;
      grid-template-columns: minmax(0, 2fr) minmax(240px, 1fr);
      gap: 24px;
      align-items: start;
      padding: 16px;
      margin-bottom: 28px;
    }
    video {
      display: block;
      width: 100%;
      aspect-ratio: 16 / 9;
      border-radius: var(--radius-sm);
      background: var(--nav-bg);
    }
    .player-info {
      padding-top: 4px;
    }
    .player-info h2 {
      margin: 6px 0 8px;
      font-size: 20px;
      line-height: 1.3;
    }
    .player-info p {
      margin: 0 0 10px;
    }
    .eyebrow {
      font-size: 12px;
      font-weight: 600;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--brand);
    }
    .time {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 13px;
      color: var(--text-3);
    }
    p.time {
      display: flex;
    }
    .next {
      margin-top: 4px;
    }
    .group {
      margin-bottom: 28px;
    }
    .group-title {
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 0 0 12px;
      font-size: 16px;
    }
    .count {
      padding: 1px 8px;
      border-radius: 999px;
      background: var(--gray-bg);
      color: var(--text-2);
      font-size: 12px;
      font-weight: 600;
    }
    .grid {
      list-style: none;
      margin: 0;
      padding: 0;
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
      gap: 16px;
    }
    .item {
      display: flex;
      flex-direction: column;
      width: 100%;
      height: 100%;
      padding: 0;
      overflow: hidden;
      text-align: left;
      font: inherit;
      color: inherit;
      cursor: pointer;
      transition:
        box-shadow 120ms ease,
        transform 120ms ease;
    }
    .item:hover {
      transform: translateY(-1px);
      box-shadow: var(--shadow-lg);
    }
    .item.active {
      outline: 2px solid var(--brand);
      outline-offset: -2px;
    }
    .thumb {
      position: relative;
      display: block;
    }
    .thumb img {
      display: block;
      width: 100%;
      aspect-ratio: 16 / 9;
      object-fit: cover;
      background: var(--nav-bg);
    }
    .play {
      position: absolute;
      inset: 0;
      display: grid;
      place-items: center;
      color: #fff;
      opacity: 0;
      background: rgb(15 23 42 / 0.35);
      transition: opacity 120ms ease;
    }
    .item:hover .play,
    .item:focus-visible .play {
      opacity: 1;
    }
    .item-text {
      display: flex;
      flex-direction: column;
      gap: 4px;
      padding: 12px 14px 14px;
    }
    @media (max-width: 900px) {
      .player {
        grid-template-columns: 1fr;
      }
    }
    @media (prefers-reduced-motion: reduce) {
      .item {
        transition: none;
      }
      .item:hover {
        transform: none;
      }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ManualsPage {
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  protected readonly manuals = signal<Manual[]>([]);
  protected readonly selectedId = signal<string | null>(this.route.snapshot.queryParamMap.get('v'));
  protected readonly error = signal(false);

  /** Grupos na ordem em que aparecem no índice. */
  protected readonly sections = computed(() => {
    const groups: { name: string; items: Manual[] }[] = [];
    for (const m of this.manuals()) {
      const group = groups.find((g) => g.name === m.section);
      if (group) group.items.push(m);
      else groups.push({ name: m.section, items: [m] });
    }
    return groups;
  });

  protected readonly current = computed(() => {
    const list = this.manuals();
    return list.find((m) => m.id === this.selectedId()) ?? list[0] ?? null;
  });

  protected readonly next = computed(() => {
    const list = this.manuals();
    const index = list.findIndex((m) => m.id === this.current()?.id);
    return index >= 0 ? (list[index + 1] ?? null) : null;
  });

  constructor() {
    inject(HttpClient)
      .get<Manual[]>(`${MANUALS_BASE}/manuais.json`)
      .subscribe({
        next: (list) => this.manuals.set(list),
        error: () => this.error.set(true),
      });
  }

  protected video(m: Manual): string {
    return `${MANUALS_BASE}/${m.id}.mp4`;
  }

  protected poster(m: Manual): string {
    return `${MANUALS_BASE}/${m.id}.jpg`;
  }

  protected length(m: Manual): string {
    return duration(m.seconds);
  }

  protected position(m: Manual): number {
    return this.manuals().findIndex((x) => x.id === m.id) + 1;
  }

  protected select(m: Manual): void {
    this.selectedId.set(m.id);
    void this.router.navigate([], { queryParams: { v: m.id }, replaceUrl: true });
    // Volta ao player (no teste, o jsdom não tem matchMedia nem scrollTo)
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? true;
    window.scrollTo?.({ top: 0, behavior: reduce ? 'auto' : 'smooth' });
  }
}
