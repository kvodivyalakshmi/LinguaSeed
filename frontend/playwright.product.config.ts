import { defineConfig } from '@playwright/test'
import local from './playwright.config'

// Start a separate disposable registry so existing workflows still begin empty.
export default defineConfig({ ...local, testMatch: 'product.spec.ts' })
