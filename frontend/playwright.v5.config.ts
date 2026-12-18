import {defineConfig} from '@playwright/test'
import base from './playwright.config'

export default defineConfig(base,{reporter:[['list'],['json',{outputFile:'../artifacts/v5/frontend-tests.json'}]]})
