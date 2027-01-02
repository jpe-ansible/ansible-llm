# Changelog

## [0.21.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.21.0...v0.21.1) (2027-01-02)


### Performance Improvements

* **site:** read no secrets in a baseline-only run ([#116](https://github.com/jpe-ansible/ansible-llm/issues/116)) ([44384d0](https://github.com/jpe-ansible/ansible-llm/commit/44384d0a34291dd55fc050c2dc64c3b6c1ac2f1b))

## [0.21.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.20.0...v0.21.0) (2027-01-02)


### Features

* **llm_router:** serve Luna by default and Sol by name ([#96](https://github.com/jpe-ansible/ansible-llm/issues/96)) ([5a546c2](https://github.com/jpe-ansible/ansible-llm/commit/5a546c29959fb45090c334a7f9e785517b037e54))

## [0.20.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.19.0...v0.20.0) (2027-01-02)


### Features

* run the router's key step and drift report by themselves ([#113](https://github.com/jpe-ansible/ansible-llm/issues/113)) ([368a3d4](https://github.com/jpe-ansible/ansible-llm/commit/368a3d4421a7ad45e36e0a6da4aafd1b261dd0be))


### Bug Fixes

* **docling_serve:** pass the published port ([#114](https://github.com/jpe-ansible/ansible-llm/issues/114)) ([0fa8212](https://github.com/jpe-ansible/ansible-llm/commit/0fa821263806d1de4ff32ad9d1831ee6cc9ec0f0))

## [0.19.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.18.3...v0.19.0) (2027-01-02)


### Features

* **llm-models:** put GLM-OCR in the fast class of time limit ([#103](https://github.com/jpe-ansible/ansible-llm/issues/103)) ([19624d7](https://github.com/jpe-ansible/ansible-llm/commit/19624d733fecda5a2e6c51deeca02c23453030b5))

## [0.18.3](https://github.com/jpe-ansible/ansible-llm/compare/v0.18.2...v0.18.3) (2027-01-02)


### Bug Fixes

* **llm_router:** read the reader domains from the app login rows ([#108](https://github.com/jpe-ansible/ansible-llm/issues/108)) ([50e8580](https://github.com/jpe-ansible/ansible-llm/commit/50e8580a031895ae44e7cd59a551b4b78d0cd932))

## [0.18.2](https://github.com/jpe-ansible/ansible-llm/compare/v0.18.1...v0.18.2) (2027-01-02)


### Bug Fixes

* **llm_router:** load the two profile lists of the Hermes role ([#106](https://github.com/jpe-ansible/ansible-llm/issues/106)) ([5046361](https://github.com/jpe-ansible/ansible-llm/commit/50463618d30ecfdf460e53236f68342c87166f5f))

## [0.18.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.18.0...v0.18.1) (2027-01-02)


### Bug Fixes

* **gpu:** take the Docker engine of the trial from the platform collection ([#102](https://github.com/jpe-ansible/ansible-llm/issues/102)) ([201094e](https://github.com/jpe-ansible/ansible-llm/commit/201094ed35e15dd0352975cee3f9ca4a9822c60c))

## [0.18.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.17.0...v0.18.0) (2027-01-02)


### Features

* **inventory:** set one input per class of router time limit ([#99](https://github.com/jpe-ansible/ansible-llm/issues/99)) ([9d887cb](https://github.com/jpe-ansible/ansible-llm/commit/9d887cb1b2a04c384918e04c78c8e7c5860865e1))

## [0.17.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.16.0...v0.17.0) (2026-12-31)


### Features

* **baseline:** cover every managed guest ([#88](https://github.com/jpe-ansible/ansible-llm/issues/88)) ([58e29ed](https://github.com/jpe-ansible/ansible-llm/commit/58e29ed8e47f6ab387bbeac082c7e51e5f7c0009))

## [0.16.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.15.2...v0.16.0) (2026-12-31)


### Features

* add Docling and freeLLM plays ([#87](https://github.com/jpe-ansible/ansible-llm/issues/87)) ([63be9d9](https://github.com/jpe-ansible/ansible-llm/commit/63be9d9a4899eea9f2f2b21aad69966542e94c0f))

## [0.15.2](https://github.com/jpe-ansible/ansible-llm/compare/v0.15.1...v0.15.2) (2026-12-31)


### Bug Fixes

* **ansible:** read host facts in every run ([#93](https://github.com/jpe-ansible/ansible-llm/issues/93)) ([2f72663](https://github.com/jpe-ansible/ansible-llm/commit/2f726637662c4bdd6f9e744a5e6e785a6c8272ce))

## [0.15.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.15.0...v0.15.1) (2026-12-31)


### Performance Improvements

* **inventory:** read an app login only for the guests that use it ([#91](https://github.com/jpe-ansible/ansible-llm/issues/91)) ([57278c0](https://github.com/jpe-ansible/ansible-llm/commit/57278c0959c0b51cb3d18defaefc1463688a3930))

## [0.15.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.14.0...v0.15.0) (2026-12-31)


### Features

* **llm_router:** swap one router key without a converge ([#89](https://github.com/jpe-ansible/ansible-llm/issues/89)) ([d03e616](https://github.com/jpe-ansible/ansible-llm/commit/d03e616d7241665838025e8788c75b09dbcd88b6))

## [0.14.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.13.1...v0.14.0) (2026-12-30)


### Features

* upgrade the packages of our guests with their own playbook ([#68](https://github.com/jpe-ansible/ansible-llm/issues/68)) ([2a52a49](https://github.com/jpe-ansible/ansible-llm/commit/2a52a49981b54187a316ca2132757cce9d6439a4))

## [0.13.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.13.0...v0.13.1) (2026-12-29)


### Bug Fixes

* **open_webui:** use the key the router registers for the chat page ([#80](https://github.com/jpe-ansible/ansible-llm/issues/80)) ([a4fc917](https://github.com/jpe-ansible/ansible-llm/commit/a4fc917a21784e611d89d87a847955b16715c0d3))

## [0.13.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.12.0...v0.13.0) (2026-12-29)


### Features

* **open_webui:** add the play for the chat page ([#77](https://github.com/jpe-ansible/ansible-llm/issues/77)) ([2bf12dc](https://github.com/jpe-ansible/ansible-llm/commit/2bf12dca19cad1a70c872db241fef1238c60dc28))

## [0.12.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.11.1...v0.12.0) (2026-12-29)


### Features

* configure the router for outside clients ([#73](https://github.com/jpe-ansible/ansible-llm/issues/73)) ([08ff1b4](https://github.com/jpe-ansible/ansible-llm/commit/08ff1b4a16b15d4ec11f16b0bee13128e06b6af2))

## [0.11.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.11.0...v0.11.1) (2026-12-29)


### Bug Fixes

* **tests:** follow the gateway defaults of router collection 0.23 ([#74](https://github.com/jpe-ansible/ansible-llm/issues/74)) ([17c0573](https://github.com/jpe-ansible/ansible-llm/commit/17c0573b2482e0b39981ec03ead4a22dc0fd10f7))

## [0.11.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.10.3...v0.11.0) (2026-12-29)


### Features

* **agentgateway:** add the play for the agent gateway ([#69](https://github.com/jpe-ansible/ansible-llm/issues/69)) ([cf58fca](https://github.com/jpe-ansible/ansible-llm/commit/cf58fca800f892abe00dc798f263c2abbd6c33f7))

## [0.10.3](https://github.com/jpe-ansible/ansible-llm/compare/v0.10.2...v0.10.3) (2026-12-29)


### Bug Fixes

* **tests:** compare the router tests with the released catalog and key limits ([#70](https://github.com/jpe-ansible/ansible-llm/issues/70)) ([b7db8c5](https://github.com/jpe-ansible/ansible-llm/commit/b7db8c5f22fee510f242ab9639ee046364f6396c))

## [0.10.2](https://github.com/jpe-ansible/ansible-llm/compare/v0.10.1...v0.10.2) (2026-12-28)


### Bug Fixes

* **llm-serving:** select the container play by the chosen profile ([#66](https://github.com/jpe-ansible/ansible-llm/issues/66)) ([0998f5e](https://github.com/jpe-ansible/ansible-llm/commit/0998f5e8a2ad58e2b11a92e47414d87109249800))

## [0.10.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.10.0...v0.10.1) (2026-12-28)


### Bug Fixes

* **llm-cache:** use declared cache mount ([#59](https://github.com/jpe-ansible/ansible-llm/issues/59)) ([93303f2](https://github.com/jpe-ansible/ansible-llm/commit/93303f23dc66f838f4768509e268a3294ab71d01))

## [0.10.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.9.1...v0.10.0) (2026-12-28)


### Features

* **llm_router:** read the router keys of four applications again ([#63](https://github.com/jpe-ansible/ansible-llm/issues/63)) ([3934b64](https://github.com/jpe-ansible/ansible-llm/commit/3934b649954f686c9d39ff6edfd5862c724a5402))
* **llm-router:** give the large role a server of its own ([#27](https://github.com/jpe-ansible/ansible-llm/issues/27)) ([126da9e](https://github.com/jpe-ansible/ansible-llm/commit/126da9e7b4766dbfe3ee2f8956bbcf71bfbb2e0b))

## [0.9.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.9.0...v0.9.1) (2026-12-28)


### Bug Fixes

* **llm_router:** read only router keys with an arrangement entry ([#61](https://github.com/jpe-ansible/ansible-llm/issues/61)) ([67fcff8](https://github.com/jpe-ansible/ansible-llm/commit/67fcff8054681f2abe9b05bfb73a48c1f52ab825))

## [0.9.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.8.0...v0.9.0) (2026-12-28)


### Features

* **llm_router:** read the router keys of four more applications ([#38](https://github.com/jpe-ansible/ansible-llm/issues/38)) ([62eb27f](https://github.com/jpe-ansible/ansible-llm/commit/62eb27fad42113cfca01e9a457701c4a90b74e12))

## [0.8.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.7.0...v0.8.0) (2026-12-28)


### Features

* **llm-router:** register the Claude setup route, switched off ([#52](https://github.com/jpe-ansible/ansible-llm/issues/52)) ([170c030](https://github.com/jpe-ansible/ansible-llm/commit/170c030b78f84b63dfd2e2c8e4bba7389d5bf7e4))

## [0.7.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.6.2...v0.7.0) (2026-12-28)


### Features

* **llm-router:** default the medium GPU model to xhigh reasoning effort ([#54](https://github.com/jpe-ansible/ansible-llm/issues/54)) ([ae8afb6](https://github.com/jpe-ansible/ansible-llm/commit/ae8afb60da8306d25edeb85f9936ccfa97fa4c82))

## [0.6.2](https://github.com/jpe-ansible/ansible-llm/compare/v0.6.1...v0.6.2) (2026-12-27)


### Bug Fixes

* **renovate:** track every version pin ([#50](https://github.com/jpe-ansible/ansible-llm/issues/50)) ([eedd441](https://github.com/jpe-ansible/ansible-llm/commit/eedd441a9e68aa2dd33bbc6f8514b5f3b1d90a95))

## [0.6.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.6.0...v0.6.1) (2026-12-27)


### Performance Improvements

* **ci:** reuse verified checks on identical content ([#47](https://github.com/jpe-ansible/ansible-llm/issues/47)) ([2648618](https://github.com/jpe-ansible/ansible-llm/commit/26486186ad0f041c748beb0327541a2d4059dbb2))

## [0.6.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.5.2...v0.6.0) (2026-12-27)


### Features

* **llm_router:** let agent keys search the web ([#42](https://github.com/jpe-ansible/ansible-llm/issues/42)) ([33795ec](https://github.com/jpe-ansible/ansible-llm/commit/33795ecfda9b6b4ee075165bf9f266a4b5d736c1))

## [0.5.2](https://github.com/jpe-ansible/ansible-llm/compare/v0.5.1...v0.5.2) (2026-12-26)


### Bug Fixes

* **deps:** take every collection from its source repository ([#39](https://github.com/jpe-ansible/ansible-llm/issues/39)) ([b639563](https://github.com/jpe-ansible/ansible-llm/commit/b639563f2ee8674fa45d3f22876985d7f4fc7e4b))

## [0.5.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.5.0...v0.5.1) (2026-12-26)


### Bug Fixes

* **llm-router:** restore inventory private review chain ([#35](https://github.com/jpe-ansible/ansible-llm/issues/35)) ([2157feb](https://github.com/jpe-ansible/ansible-llm/commit/2157feb5bbfb2034033857e697d4608f92b97655))

## [0.5.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.4.1...v0.5.0) (2026-12-26)


### Features

* **agentgateway:** let a proxied server use one agent's own gateway key ([#33](https://github.com/jpe-ansible/ansible-llm/issues/33)) ([358f0a2](https://github.com/jpe-ansible/ansible-llm/commit/358f0a20762e2c1fba9f584fc42591c81aae700c))

## [0.4.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.4.0...v0.4.1) (2026-12-26)


### Performance Improvements

* **ci:** balance pytest jobs by measured durations ([#32](https://github.com/jpe-ansible/ansible-llm/issues/32)) ([5c48742](https://github.com/jpe-ansible/ansible-llm/commit/5c48742b5bb8254a03f205f2ce6b54908c063c39))

## [0.4.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.3.0...v0.4.0) (2026-12-25)


### Features

* **registry:** offer the OCR model under the name ocr ([#24](https://github.com/jpe-ansible/ansible-llm/issues/24)) ([390ff99](https://github.com/jpe-ansible/ansible-llm/commit/390ff99250c18985f2ff7fd13dbd362c411ca2c2))

## [0.3.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.2.1...v0.3.0) (2026-12-25)


### Features

* **registry:** register GLM-OCR as the OCR model ([#19](https://github.com/jpe-ansible/ansible-llm/issues/19)) ([2745e30](https://github.com/jpe-ansible/ansible-llm/commit/2745e305412911e5239cd51207a57f64382df73c))

## [0.2.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.2.0...v0.2.1) (2026-12-24)


### Bug Fixes

* register a served model id as disabled ([#17](https://github.com/jpe-ansible/ansible-llm/issues/17)) ([62f3f06](https://github.com/jpe-ansible/ansible-llm/commit/62f3f06a45c02471803459254ab0fee8d8b8b092))

## [0.2.0](https://github.com/jpe-ansible/ansible-llm/compare/v0.1.3...v0.2.0) (2026-12-24)


### Features

* name the router keys that reach local models only ([#11](https://github.com/jpe-ansible/ansible-llm/issues/11)) ([0c505bc](https://github.com/jpe-ansible/ansible-llm/commit/0c505bc0e8bfad731965b46f58b03847cc333b57))

## [0.1.3](https://github.com/jpe-ansible/ansible-llm/compare/v0.1.2...v0.1.3) (2026-12-24)


### Bug Fixes

* **tests:** expect the public review key to stay on local models ([#10](https://github.com/jpe-ansible/ansible-llm/issues/10)) ([ff4d1cf](https://github.com/jpe-ansible/ansible-llm/commit/ff4d1cfd09498c0fa33fb4ef01f08b686cac15f0))

## [0.1.2](https://github.com/jpe-ansible/ansible-llm/compare/v0.1.1...v0.1.2) (2026-12-24)


### Bug Fixes

* keep the GPU profile play off guests that llama.cpp serves ([#8](https://github.com/jpe-ansible/ansible-llm/issues/8)) ([fab19cc](https://github.com/jpe-ansible/ansible-llm/commit/fab19cc273c8dfedd00f27cdd3f520ba837d1c52))

## [0.1.1](https://github.com/jpe-ansible/ansible-llm/compare/v0.1.0...v0.1.1) (2026-12-24)


### Bug Fixes

* name the agent of every published Hermes guest ([#6](https://github.com/jpe-ansible/ansible-llm/issues/6)) ([cb43b2c](https://github.com/jpe-ansible/ansible-llm/commit/cb43b2cd123e13b233c63accbaa28e9fae913785))
* show the router config diff and the time of each task ([#5](https://github.com/jpe-ansible/ansible-llm/issues/5)) ([e869fb9](https://github.com/jpe-ansible/ansible-llm/commit/e869fb958acf6479a83fcc63a5aac86ad7c10c5e))

## 0.1.0 (2026-12-24)


### Features

* deploy the model servers and the router from this repository ([#2](https://github.com/jpe-ansible/ansible-llm/issues/2)) ([b5d628b](https://github.com/jpe-ansible/ansible-llm/commit/b5d628b8cbb8db2865771e0a4c835337c287b0e6))
