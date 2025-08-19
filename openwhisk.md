* `wsk action invoke /whisk.system/samples/greeting --result` : to invoke the action greeting in the package sample and in the namespace whisk.system and imediately get the result (--result). It's called synchronous invocation, because the CLI bloacks until the activation completes and the result is available from the OpenWhisk platform. To invoke an action asynchronously just remove the --result

* `wsk activation get <activation_id>` : to retrieve the activation record
* `wsk activation list`: lists all activations
* `wsk activation get --last`: retrieves the most recent activation record
* `wsk activation result <activationId>`: retrieves only the result of the activation (or use --last to get the most recent result).
* `wsk activation logs <activationId>`: retrieves only the logs of the activation.
* `wsk activation logs <activationId> --strip` : strips metadata from each log line so the logs are easier to read.

https://github.com/apache/openwhisk/blob/master/docs/actions.md#the-basics