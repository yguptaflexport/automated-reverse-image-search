# Hackathon Template

## Template Repository for Hackathon Projects ##

This template helps you start your hackathon project quickly *and safely* by including pre‑configured setup for Cycode, Flexport’s security scanning software.

By scanning code before committing it helps: 
- Prevent accidental exposure of secrets in source control
- Avoid time‑consuming secret rotations during or after the hackathon
- Keep Flexport’s security posture strong

### Enable Cycode pre-commit Hooks

#### Quick Setup (recommended)
Follow these quick steps to set up the hooks locally.

Run the setup script included in the template:

```shell
./install-cycode.sh
```

The script will automatically prompt you to sign in to Cycode if you haven’t done so before. 

#### Manual Setup
Use these steps to install pre-commit and Cycode manually. 

1. Install pre-commit:

```shell 
brew install pre-commit
```

2. Install cycode-cli:

```shell
brew install cycode
```

3. Configure the hooks:

```shell 
 pre-commit install 
```

4. Authenticate to Cycode: 

```shell
cycode auth
```

#### Verify installation
You can confirm the hooks are in place with:

```shell
pre-commit run --all-files
```

You should see this message indicating that the install was successful: 

```shell
Cycode Secrets pre-commit defender.......................................Passed
```

#### Additional Information
https://flexport.atlassian.net/wiki/spaces/EN/pages/4095017386/Steps+to+setup+Cycode+Secret+Pre-Commit+Hook