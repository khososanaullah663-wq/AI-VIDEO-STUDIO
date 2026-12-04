import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import App from './App';

vi.mock('./api', () => ({ api: { projects: vi.fn().mockResolvedValue([]), media: vi.fn().mockResolvedValue([]), scenes: vi.fn().mockResolvedValue([]), providers: vi.fn().mockResolvedValue({}), createProject: vi.fn().mockResolvedValue({ id: 1, title: 'Untitled film', topic: '', format: 'youtube', aspect_ratio: '16:9' }), createScene: vi.fn(), updateScene: vi.fn(), deleteScene: vi.fn(), upload: vi.fn(), script: vi.fn(), render: vi.fn() } }));

describe('AI Video Studio', () => {
  it('shows editor workspace and accepts a project action', async () => {
    render(<App />);
    expect(screen.getByText('Make your next story')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /New project/i }));
    await waitFor(() => expect(screen.getByLabelText('PROJECT')).toBeInTheDocument());
  });
  it('exposes local script and platform export controls', () => {
    render(<App />);
    expect(screen.getByRole('button', { name: /Generate locally/i })).toBeInTheDocument();
    expect(screen.getByLabelText('Aspect ratio')).toBeInTheDocument();
    expect(screen.getByText(/Video generation is not configured/i)).toBeInTheDocument();
  });
});
