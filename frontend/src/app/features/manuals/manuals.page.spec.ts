import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { beforeEach, describe, expect, it } from 'vitest';
import { duration, Manual, ManualsPage } from './manuals.page';

const MANUALS: Manual[] = [
  {
    id: 'boas-vindas',
    section: 'Comece por aqui',
    title: 'Boas-vindas',
    description: 'a',
    seconds: 81,
  },
  {
    id: 'cadastro-licitacao',
    section: 'Cadastros',
    title: 'Cadastrar',
    description: 'b',
    seconds: 60,
  },
  { id: 'cadastro-orgaos', section: 'Cadastros', title: 'Órgãos', description: 'c', seconds: 45 },
];

describe('ManualsPage', () => {
  let backend: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [ManualsPage],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    backend = TestBed.inject(HttpTestingController);
  });

  async function render() {
    const fixture = TestBed.createComponent(ManualsPage);
    fixture.detectChanges();
    return { fixture, el: fixture.nativeElement as HTMLElement };
  }

  it('separa os vídeos por seção, na ordem do índice, e abre o primeiro', async () => {
    const { fixture, el } = await render();
    backend.expectOne('/videos/manuais/manuais.json').flush(MANUALS);
    fixture.detectChanges();
    await fixture.whenStable();

    const groups = [...el.querySelectorAll('.group-title')].map((h) => h.textContent?.trim());
    expect(groups).toEqual(['Comece por aqui 1', 'Cadastros 2']);
    expect(el.querySelector('video')?.getAttribute('src')).toBe('/videos/manuais/boas-vindas.mp4');
    expect(el.querySelector('#manual-atual')?.textContent).toContain('1. Boas-vindas');
    expect(el.querySelector('.next')?.textContent).toContain('Próximo: Cadastrar');
  });

  it('troca o vídeo ao escolher outro manual', async () => {
    const { fixture, el } = await render();
    backend.expectOne('/videos/manuais/manuais.json').flush(MANUALS);
    fixture.detectChanges();

    el.querySelectorAll<HTMLButtonElement>('.item')[2].click();
    fixture.detectChanges();
    await fixture.whenStable();

    expect(el.querySelector('video')?.getAttribute('src')).toBe(
      '/videos/manuais/cadastro-orgaos.mp4',
    );
    expect(el.querySelector('.next')).toBeNull(); // último da lista
  });

  it('avisa quando o índice não carrega', async () => {
    const { fixture, el } = await render();
    backend
      .expectOne('/videos/manuais/manuais.json')
      .flush('erro', { status: 404, statusText: 'Not Found' });
    fixture.detectChanges();

    expect(el.querySelector('[role=alert]')?.textContent).toContain('Não foi possível carregar');
  });

  it('formata a duração', () => {
    expect(duration(45)).toBe('45 s');
    expect(duration(60)).toBe('1 min');
    expect(duration(81)).toBe('1 min 21 s');
  });
});
